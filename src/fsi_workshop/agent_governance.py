"""Notebook 58: agent identity and approved-model governance for Claude.

Three deterministic checks and one guarded Azure Policy request:

* ``identity_findings`` reads the D07 approver directory and checks that the AI agent
  identity can never act as a checker, and that dual-role people are flagged for the
  per-payment maker-is-not-checker control.
* ``estate_identity_gaps`` reads the D08 agent estate and lists agents without an Entra
  Agent ID, an owner or sponsor, a model-inventory record, or an approved deployment.
* ``mirror_approved_models_policy`` mirrors the rule of the built-in Azure Policy
  definition "Foundry model deployments should only use approved models"
  (``aafe3651-cb78-4f68-9f81-e7e41509110f``, version 1.0.2) over a deployment list, so a
  learner sees the verdict the policy would record. The deployment list returned by the
  management plane does not carry the data-plane ``model.publisher`` or ``model.assetId``
  aliases, so the mirror uses ``model.format`` as the publisher and says so.
* ``inventory_findings`` is the stricter model-risk layer: a publisher can be allowed while
  a specific model version is not in the approved inventory.
* ``assignment_request`` builds the ``az policy assignment create`` arguments and refuses
  anything except the Audit effect at a dedicated ``fsiws-gov-*`` resource group.

Every check fails closed: a missing or malformed field is reported as a finding, never
skipped.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

from fsi_workshop.data import load_dataset, synthetic_dir

APPROVED_MODELS_POLICY_ID = "aafe3651-cb78-4f68-9f81-e7e41509110f"
APPROVED_MODELS_POLICY_VERSION = "1.0.2"
ASSIGNMENT_NAME = "fsiws-approved-models-audit"
ALLOWED_EFFECT = "Audit"
# The publishers Meridian's model-risk committee allows on the shared Foundry resource.
ALLOWED_PUBLISHERS = ("Anthropic", "OpenAI")
# The approved model inventory (POL-MRM-AI): model name -> inventory id. Anything else,
# including an older Claude version from an allowed publisher, needs a model-risk review.
APPROVED_MODEL_INVENTORY = {
    "claude-opus-5-5": "MRM-MODEL-001",
    "claude-sonnet-5-5": "MRM-MODEL-002",
    "claude-haiku-5-5": "MRM-MODEL-003",
    "gpt-5.5": "MRM-MODEL-010",
    "text-embedding-3-large": "MRM-MODEL-020",
}
_GOV_RG = re.compile(r"^fsiws-gov-[a-z0-9-]{1,40}$|^fsiws-gov-rg$")
_SUBSCRIPTION = re.compile(r"^[0-9a-fA-F-]{36}$")


def load_approver_directory() -> list[dict[str, Any]]:
    path = synthetic_dir() / "payments_ops" / "approver_directory.json"
    return list(json.loads(path.read_text(encoding="utf-8"))["approvers"])


def identity_findings(approvers: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Separation-of-duties findings over the approver directory.

    ``violation`` rows must be fixed before the agent goes live; ``control`` rows are
    acceptable only because a per-payment control (maker is never checker) exists.
    """
    findings: list[dict[str, str]] = []
    seen: Counter[str] = Counter()
    for row in approvers:
        pid = row.get("approver_id")
        if not isinstance(pid, str) or not pid:
            findings.append({"principal": "?", "severity": "violation", "reason": "missing_principal_id"})
            continue
        seen[pid] += 1
        kind = row.get("kind")
        can_make, can_check = row.get("can_make"), row.get("can_check")
        limit = row.get("approval_limit_usd")
        if kind not in ("person", "ai_agent") or not isinstance(can_make, bool) or not isinstance(can_check, bool) \
                or isinstance(limit, bool) or not isinstance(limit, (int, float)) or limit < 0:
            findings.append({"principal": pid, "severity": "violation", "reason": "malformed_directory_row"})
            continue
        if kind == "ai_agent" and (can_check or limit > 0):
            findings.append({"principal": pid, "severity": "violation", "reason": "agent_can_approve"})
        if kind == "ai_agent" and not row.get("entra_group"):
            findings.append({"principal": pid, "severity": "violation", "reason": "agent_without_group"})
        if can_make and can_check:
            findings.append({"principal": pid, "severity": "control", "reason": "maker_and_checker_rights"})
        if can_check and limit <= 0:
            findings.append({"principal": pid, "severity": "violation", "reason": "checker_without_limit"})
    for pid, count in seen.items():
        if count > 1:
            findings.append({"principal": pid, "severity": "violation", "reason": "duplicate_principal"})
    return findings


def estate_identity_gaps(rows: list[dict[str, Any]] | None = None) -> dict[str, list[str]]:
    """D08 identity gaps and deployment approval, separate from model-version approval."""
    rows = load_dataset("agent_estate_cost") if rows is None else rows
    gaps: dict[str, list[str]] = {"missing_entra_agent_id": [], "missing_owner_or_sponsor": [],
                                  "not_in_model_inventory": [], "unapproved_deployment": []}
    for r in rows:
        aid = r.get("agent_id", "?")
        if r.get("entra_agent_id_registered") is not True:
            gaps["missing_entra_agent_id"].append(aid)
        if not r.get("owner") or not r.get("sponsor"):
            gaps["missing_owner_or_sponsor"].append(aid)
        if not r.get("model_inventory_id"):
            gaps["not_in_model_inventory"].append(aid)
        models = r.get("models")
        if not isinstance(models, list) or not models or any(
                not isinstance(m, dict)
                or not isinstance(m.get("deployment"), str) or not m["deployment"].strip()
                or m.get("in_approved_ai_inventory") is not True for m in models):
            gaps["unapproved_deployment"].append(aid)
    return gaps


def _model(dep: dict[str, Any]) -> dict[str, Any]:
    model = (dep.get("properties") or {}).get("model") if isinstance(dep, dict) else None
    return model if isinstance(model, dict) else {}


def mirror_approved_models_policy(
    deployments: list[dict[str, Any]],
    allowed_publishers: tuple[str, ...] | list[str] = ALLOWED_PUBLISHERS,
    allowed_asset_ids: tuple[str, ...] | list[str] = (),
) -> list[dict[str, Any]]:
    """Mirror the built-in rule: non-compliant when the publisher is not allowed AND no
    allowed asset id is contained in the model's asset id. Missing publisher fails closed."""
    out = []
    for dep in deployments:
        model = _model(dep)
        publisher = model.get("publisher") or model.get("format")
        source = "publisher" if model.get("publisher") else "format (publisher alias not in ARM view)"
        asset = model.get("assetId") or ""
        name = model.get("name") or "?"
        if not isinstance(publisher, str) or not publisher:
            verdict, reason = "NonCompliant", "unknown_publisher"
        elif publisher in allowed_publishers:
            verdict, reason = "Compliant", "publisher_allowed"
        elif asset and any(a and a in asset for a in allowed_asset_ids):
            verdict, reason = "Compliant", "asset_allowed"
        else:
            verdict, reason = "NonCompliant", "publisher_not_allowed"
        out.append({"model": name, "version": str(model.get("version", "?")), "publisher": publisher or "?",
                    "publisher_source": source, "verdict": verdict, "reason": reason})
    return out


def inventory_findings(deployments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Model-risk layer: every deployed model must be in the approved inventory."""
    out = []
    for dep in deployments:
        model = _model(dep)
        name = model.get("name")
        inv = APPROVED_MODEL_INVENTORY.get(name) if isinstance(name, str) else None
        out.append({"model": name or "?", "publisher": model.get("format") or "?",
                    "inventory_id": inv, "verdict": "approved" if inv else "needs_model_risk_review"})
    return out


def summarize(rows: list[dict[str, Any]], key: str = "verdict") -> list[tuple[str, str, str, int]]:
    """Collapse per-deployment rows to (publisher, model, verdict, count) so outputs carry
    model names only, never deployment names."""
    counts = Counter((r["publisher"], r["model"], r[key]) for r in rows)
    return sorted((p, m, v, n) for (p, m, v), n in counts.items())


def assignment_request(subscription_id: str, resource_group: str, effect: str = ALLOWED_EFFECT,
                       allowed_publishers: tuple[str, ...] | list[str] = ALLOWED_PUBLISHERS) -> list[str]:
    """Arguments for ``az policy assignment create``. Refuses Deny, Disabled, any scope
    above a resource group, and any resource group that is not a dedicated fsiws-gov one."""
    if effect != ALLOWED_EFFECT:
        raise ValueError(f"only the {ALLOWED_EFFECT} effect is allowed in this workshop, not {effect!r}")
    if not isinstance(subscription_id, str) or not _SUBSCRIPTION.match(subscription_id):
        raise ValueError("subscription_id must be a subscription GUID")
    if not isinstance(resource_group, str) or not _GOV_RG.match(resource_group):
        raise ValueError("assign only at a dedicated fsiws-gov-* resource group, never a shared or subscription scope")
    if not allowed_publishers or not all(isinstance(p, str) and p for p in allowed_publishers):
        raise ValueError("allowed_publishers must be a non-empty list of names")
    params = {"effect": {"value": effect}, "allowedPublishers": {"value": list(allowed_publishers)},
              "allowedAssetIds": {"value": []}}
    return ["policy", "assignment", "create", "--name", ASSIGNMENT_NAME,
            "--display-name", "FSI workshop 58: approved model publishers (Audit)",
            "--policy", APPROVED_MODELS_POLICY_ID,
            "--scope", f"/subscriptions/{subscription_id}/resourceGroups/{resource_group}",
            "--params", json.dumps(params), "--subscription", subscription_id]


def committee_prompt(identity: list[dict[str, str]], estate: dict[str, list[str]],
                     policy_summary: list[tuple[str, str, str, int]],
                     inventory_summary: list[tuple[str, str, str, int]]) -> str:
    """The Claude request: facts only, no identifiers beyond synthetic ids and model names."""
    facts = {"identity_findings": identity, "estate_gaps": estate,
             "approved_models_policy_mirror": [list(x) for x in policy_summary],
             "model_inventory": [list(x) for x in inventory_summary]}
    return ("You are drafting a note for Meridian Financial Group's model-risk committee. Using only the "
            "facts in the JSON below, write at most 150 words: (1) whether the AI agent identity can approve "
            "payments, (2) the agent-estate identity gaps by agent id, (3) which deployed models fall outside "
            "the approved inventory although their publisher is allowed. Do not invent facts. Say which items "
            "need a human owner's decision.\n\n" + json.dumps(facts, sort_keys=True))

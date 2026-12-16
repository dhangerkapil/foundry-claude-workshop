"""Notebook 58 helper: identity, estate, approved-model mirror and Audit-only guard."""

from __future__ import annotations

import copy
import json

import pytest

from fsi_workshop import agent_governance as g
from fsi_workshop.data import synthetic_dir

SUB = "00000000-0000-0000-0000-000000000000"


def _dep(fmt=None, name="m", publisher=None, asset=None):
    model = {"name": name, "version": "1"}
    if fmt is not None:
        model["format"] = fmt
    if publisher is not None:
        model["publisher"] = publisher
    if asset is not None:
        model["assetId"] = asset
    return {"name": "dep", "properties": {"model": model}}


def test_directory_has_no_violations_and_flags_dual_role():
    findings = g.identity_findings(g.load_approver_directory())
    assert [f for f in findings if f["severity"] == "violation"] == []
    assert {"principal": "PAYOPS-03", "severity": "control", "reason": "maker_and_checker_rights"} in findings


def test_agent_granted_checker_rights_is_a_violation():
    rows = copy.deepcopy(g.load_approver_directory())
    agent = next(r for r in rows if r["kind"] == "ai_agent")
    agent["can_check"] = True
    agent["approval_limit_usd"] = 50_000
    assert {"principal": agent["approver_id"], "severity": "violation", "reason": "agent_can_approve"} in g.identity_findings(rows)


@pytest.mark.parametrize("field, value", [("kind", None), ("can_check", "yes"), ("approval_limit_usd", True),
                                          ("approval_limit_usd", -1), ("approver_id", "")])
def test_malformed_directory_rows_fail_closed(field, value):
    rows = copy.deepcopy(g.load_approver_directory())
    rows[0][field] = value
    assert any(f["severity"] == "violation" for f in g.identity_findings(rows))


def test_duplicate_principal_is_a_violation():
    rows = g.load_approver_directory()
    assert any(f["reason"] == "duplicate_principal" for f in g.identity_findings(rows + [dict(rows[0])]))


def test_estate_gaps_match_the_d08_answer_key():
    key = json.loads((synthetic_dir() / "agent_estate_cost_answer_key.json").read_text(encoding="utf-8"))["governance_gaps"]
    gaps = g.estate_identity_gaps()
    assert gaps["missing_entra_agent_id"] == key["missing_entra_agent_id"]
    assert gaps["missing_owner_or_sponsor"] == key["missing_owner"]
    assert gaps["not_in_model_inventory"] == key["not_in_model_inventory"]
    assert gaps["unapproved_deployment"] == key["unapproved_deployment"]


def test_estate_row_without_models_is_unapproved():
    assert g.estate_identity_gaps([{"agent_id": "X", "models": []}])["unapproved_deployment"] == ["X"]


@pytest.mark.parametrize("deployment, approved, expected", [
    ("approved-custom-alias", True, []),
    ("claude-haiku-5-5", False, ["X"]),
    ("approved-custom-alias", None, ["X"]),
    ("approved-custom-alias", "true", ["X"]),
    ("approved-custom-alias", 1, ["X"]),
    ("", True, ["X"]),
    (None, True, ["X"]),
])
def test_estate_checks_deployment_approval_not_model_name(deployment, approved, expected):
    rows = [{"agent_id": "X", "models": [{"model": "claude-haiku-5-5",
             "deployment": deployment, "in_approved_ai_inventory": approved}]}]
    assert g.estate_identity_gaps(rows)["unapproved_deployment"] == expected


def test_policy_mirror_matches_the_builtin_rule():
    rows = g.mirror_approved_models_policy([
        _dep("Anthropic"), _dep("fal.ai"), _dep(None), _dep("fal.ai", asset="azureml://registries/x/models/ok/1"),
        _dep("OpenAI", publisher="Contoso"),
    ], allowed_asset_ids=["models/ok"])
    assert [(r["verdict"], r["reason"]) for r in rows] == [
        ("Compliant", "publisher_allowed"), ("NonCompliant", "publisher_not_allowed"),
        ("NonCompliant", "unknown_publisher"), ("Compliant", "asset_allowed"),
        ("NonCompliant", "publisher_not_allowed")]
    assert rows[4]["publisher_source"] == "publisher"
    assert rows[0]["publisher_source"].startswith("format")


def test_malformed_deployment_fails_closed():
    rows = g.mirror_approved_models_policy([{}, {"properties": None}, "x"])  # type: ignore[list-item]
    assert {r["verdict"] for r in rows} == {"NonCompliant"}


def test_inventory_flags_older_claude_from_an_allowed_publisher():
    rows = g.inventory_findings([_dep("Anthropic", "claude-haiku-5-5"), _dep("Anthropic", "claude-sonnet-4-6")])
    assert [r["verdict"] for r in rows] == ["approved", "needs_model_risk_review"]


def test_summary_carries_model_names_not_deployment_names():
    summary = g.summarize(g.inventory_findings([_dep("Anthropic", "claude-haiku-5-5")]))
    assert summary == [("Anthropic", "claude-haiku-5-5", "approved", 1)]
    assert "dep" not in json.dumps(summary)


def test_assignment_request_is_audit_only_at_a_dedicated_rg():
    args = g.assignment_request(SUB, "fsiws-gov-rg")
    assert args[args.index("--scope") + 1] == f"/subscriptions/{SUB}/resourceGroups/fsiws-gov-rg"
    assert json.loads(args[args.index("--params") + 1])["effect"] == {"value": "Audit"}


@pytest.mark.parametrize("sub, rg, effect", [
    (SUB, "fsiws-gov-rg", "Deny"), (SUB, "fsiws-gov-rg", "Disabled"), (SUB, "rg-shared-foundry", "Audit"),
    (SUB, "", "Audit"), (SUB, "fsiws-gov-rg/../x", "Audit"), ("not-a-guid", "fsiws-gov-rg", "Audit")])
def test_assignment_request_refuses_unsafe_requests(sub, rg, effect):
    with pytest.raises(ValueError):
        g.assignment_request(sub, rg, effect)


def test_committee_prompt_is_facts_only():
    prompt = g.committee_prompt([], {"missing_entra_agent_id": ["AGT-007"]}, [], [])
    assert "AGT-007" in prompt and "Do not invent facts" in prompt

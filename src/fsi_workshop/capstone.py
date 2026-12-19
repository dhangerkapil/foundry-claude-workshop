"""Notebook 62 capstone: one Meridian anchor customer from front door to examiner.

This module composes the published lab helpers; it re-implements none of them:

* onboarding screen: :func:`fsi_workshop.a2a_kyc.screen_name` (lab 48)
* policy citations: :func:`fsi_workshop.knowledge_iq.search_result_blocks` (lab 41)
* the $10K four-eyes rule: :func:`fsi_workshop.payment_controls.reference_verdict` (lab 57)
* AML alert to SAR draft: :mod:`fsi_workshop.aml_workflow` triage, evidence,
  grounding and the authority check in :func:`~fsi_workshop.aml_workflow.decide` (lab 46)
* identities and estate gaps: :mod:`fsi_workshop.agent_governance` (lab 58)
* cost per case: :func:`fsi_workshop.operate_cost.estate_cost_rows` (lab 60)
* board task catalog: :func:`fsi_workshop.assess.catalog_mapping` (readiness assessment)

Everything here is deterministic and offline. The only model calls are made by
:func:`cited_draft`, which the notebook calls with a :class:`BudgetGuard`.

Answer keys are read only to check a computed result, with one labelled exception:
lab 46's :func:`~fsi_workshop.aml_workflow.triage_alert` takes the SAR's required
approval level from the D03 fixture (``expected.approval_level``). The capstone
therefore checks the human-decision outcomes against fixed values in the notebook,
not against that key.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from fsi_workshop.a2a_kyc import screen_name
from fsi_workshop.agent_governance import (
    estate_identity_gaps,
    identity_findings,
    load_approver_directory,
)
from fsi_workshop.aml_workflow import (
    AnalystDecision,
    CaseOutcome,
    EvidencePack,
    ReviewRequest,
    build_evidence,
    check_grounding,
    decide,
    load_alert,
    template_narrative,
    triage_alert,
)
from fsi_workshop.assess import catalog_mapping
from fsi_workshop.budget import BudgetGuard, OtpmPacer, estimate_usd
from fsi_workshop.config import ModelSpec, repo_root
from fsi_workshop.data import load_dataset, synthetic_dir
from fsi_workshop.knowledge_iq import search_result_blocks
from fsi_workshop.operate_cost import estate_cost_rows
from fsi_workshop.payment_controls import (
    FOUR_EYES_USD,
    build_snapshot,
    load_payment_ops,
    outcome,
    reference_verdict,
)
from fsi_workshop.thinking import ADAPTIVE_HEADROOM_TOKENS, output_cap, thinking_off

ANCHOR = "A1"
ARTIFACT_DIR = Path(".artifacts") / "62-capstone"
AGENT_ACTOR = "AGT-016"  # the payments agent identity in the D07 approver directory
# D08 agents that stand behind each act of the A1 story (synthetic estate).
CASE_AGENTS = ("AGT-002", "AGT-003", "AGT-004", "AGT-006", "AGT-009", "AGT-016", "AGT-020")

# Earlier labs' local evidence. Presence and SHA-256 digests are reported; contents are
# never parsed or copied, because raw receipts can hold environment identifiers that must
# stay in .artifacts/.
PRIOR_EVIDENCE = {
    "41 Foundry IQ citations": ".artifacts/knowledge-iq/nb41.json",
    "43 loan packet extraction": ".artifacts/knowledge-iq/nb43.json",
    "46 AML to SAR workflow checkpoints": ".artifacts/46-aml-sar",
    "53 traces and insights": ".artifacts/evaluate/nb53.json",
    "54 cloud evaluations": ".artifacts/nb54",
    "56 release gate": ".artifacts/56-release-gate",
    "57 runtime policy": ".artifacts/57-runtime-policy/receipt.json",
    "60 cost per case": ".artifacts/60-cost-per-case/receipt.json",
    "61 quota and fallback": ".artifacts/61-resilience/receipt.json",
}

# Board fields and limits mirror site/src/lib/board-state.mjs (validateOverride).
BOARD_STATUSES = ("not-reviewed", "not-started", "in-planning", "planned", "in-progress", "completed",
                  "blocked", "first-party-other", "third-party", "will-not-pursue", "ms-roadmap",
                  "follow-up", "not-applicable")
BOARD_FIELDS = {"status", "notes", "owner", "targetDate", "evidence", "suggestedStatus"}
NOTES_MAX, FIELD_MAX, EVIDENCE_MAX = 1000, 200, 1000
_TASK_ID = re.compile(r"^[A-Z]{3}-\d{3}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# sanitizeText in board-state.mjs removes these characters before it measures length.
_BOARD_STRIP = re.compile("[\u0000-\u0008\u000b-\u001f\u007f\u2028\u2029\u202a-\u202e\u2066-\u2069]")


def digest(value: Any) -> str:
    """SHA-256 of canonical JSON: lets an examiner check that a section was not edited."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ the anchor


def anchor_customer(anchor: str = ANCHOR) -> dict[str, Any]:
    rows = [r for r in load_dataset("meridian_customers") if r.get("anchor") == anchor]
    if len(rows) != 1 or rows[0].get("synthetic") is not True:
        raise ValueError(f"expected exactly one synthetic D01 record for anchor {anchor!r}")
    return rows[0]


def anchor_links(anchor: str = ANCHOR) -> list[dict[str, Any]]:
    """The D01 crosswalk rows that tie the anchor to D02-D08 records, in story order."""
    rows = [r for r in load_dataset("crosswalk") if r.get("anchor") == anchor]
    if not rows or any(r.get("synthetic") is not True for r in rows):
        raise ValueError(f"no synthetic crosswalk rows for anchor {anchor!r}")
    return sorted(rows, key=lambda r: (r["story_act"], r["link_id"]))


def linked_ids(links: list[dict[str, Any]], relation: str) -> list[str]:
    return [r["record_id"] for r in links if r["relation"] == relation]


# ------------------------------------------------------------ act 1: onboarding


def onboarding_screen(customer: dict[str, Any]) -> dict[str, Any]:
    """Lab 48's deterministic screen, applied to the D01 legal name; checked against D03's key."""
    profile = {"name": customer["display_name"], "date_of_birth": customer.get("date_of_birth"),
               "country": customer["home"]["country"]}
    screen = screen_name(profile)
    key = json.loads((synthetic_dir() / "aml_screening_answer_key.json").read_text(encoding="utf-8"))
    expected = next(c for c in key["checks"] if c["customer_id"] == customer["customer_id"])
    agrees = screen["potential_match"] is (expected["expected_result"] != "no_alert_below_threshold")
    return {"screen": screen, "check_id": expected["check_id"], "expected_result": expected["expected_result"],
            "agrees_with_answer_key": agrees, "kyc": dict(customer["kyc"])}


# ---------------------------------------------------------------- act 2: credit


def open_aml_cases(customer_id: str) -> list[dict[str, str]]:
    """Open D03 cases for the customer (inputs only, never the ``expected`` key)."""
    out = []
    for row in load_dataset("aml_alerts_cases"):
        if row["customer_id"] == customer_id and row["case"]["status"] == "open":
            out.append({"alert_id": row["alert_id"], "case_id": row["case"]["case_id"], "rule_id": row["rule_id"]})
    return out


def credit_route(packet_id: str, customer_id: str) -> dict[str, Any]:
    """CP-8 is the first routing step: an open financial-crime case holds the packet."""
    app = json.loads((synthetic_dir() / "loan_packets" / packet_id / "application.json").read_text(encoding="utf-8"))
    if app["applicant"].get("customer_id", customer_id) != customer_id:
        raise ValueError("loan packet belongs to a different customer")
    cases = open_aml_cases(customer_id)
    route = "hold_financial_crime_review" if cases else "continue_policy_checks"
    key = json.loads((synthetic_dir() / "loan_packets" / "answer_key.json").read_text(encoding="utf-8"))
    expected = next(p for p in key["packets"] if p["packet_id"] == packet_id)
    return {"packet_id": packet_id, "request": app["request"], "route": route, "open_cases": cases,
            "policy": "credit_policy.md CP-8, CP-9", "decided_by": "credit officer (CP-9); AI drafts only",
            "agrees_with_answer_key": route == expected["expected_route"]}


def policy_sections(spec: dict[str, list[str]]) -> list[dict[str, str]]:
    """Extract whole ``## <id> ...`` sections from synthetic policy files under data/synthetic."""
    out = []
    root = synthetic_dir().resolve()
    for rel, ids in spec.items():
        path = (root / rel).resolve()
        if not path.is_relative_to(root) or path.suffix != ".md":
            raise ValueError("policy path must be a markdown file under data/synthetic")
        text = path.read_text(encoding="utf-8")
        for sec in ids:
            match = re.search(rf"^## {re.escape(sec)}\b.*?(?=^## |\Z)", text, flags=re.M | re.S)
            if not match:
                raise ValueError(f"section {sec!r} not found in {rel}")
            out.append({"key": f"{Path(rel).stem}_{sec}".replace(".", "_").replace("-", "_"),
                        "title": f"{Path(rel).name} {sec}", "source": f"synthetic-policy/{Path(rel).name}#{sec}",
                        "content": match.group(0).strip()})
    return out


def local_retrieval(sections: list[dict[str, str]]) -> dict[str, Any]:
    """Shape local sections like lab 41's extractive Foundry IQ response.

    This is a local stand-in so the capstone runs without the Search index; lab 41
    performs the live retrieval. It lets the lab 41 validator build the blocks.
    """
    refs = [{"type": "searchIndex", "id": str(i), "docKey": s["key"],
             "sourceData": {"source": s["source"], "title": s["title"]}} for i, s in enumerate(sections)]
    payload = [{"ref_id": str(i), "title": s["title"], "content": s["content"]} for i, s in enumerate(sections)]
    return {"references": refs, "response": [{"content": [{"type": "text", "text": json.dumps(payload)}]}]}


def policy_blocks(spec: dict[str, list[str]]) -> list[dict[str, Any]]:
    sections = policy_sections(spec)
    return search_result_blocks(local_retrieval(sections), allowed_doc_keys={s["key"] for s in sections})


# ------------------------------------------------------------- act 4: payments


def payment_reviews(customer_id: str, business_date: str = "2026-12-15") -> list[dict[str, Any]]:
    """Replay lab 57's POL-PAY-001 rules over the customer's D07 payments.

    For each payment, the payments agent tries to approve it (always denied) and a
    person other than the maker asks to release it (four eyes at USD 10,000 or more).
    """
    payments, approvers = load_payment_ops()
    operators = sorted(a for a, v in approvers.items() if v["role"] == "payments_operator")
    rows = []
    for pid, pay in sorted(payments.items()):
        if pay["debtor"].get("customer_id") != customer_id:
            continue
        args = {"payment_id": pid, "amount": pay["amount"]}
        agent = reference_verdict("approve_payment", args, build_snapshot(
            pay, approvers, AGENT_ACTOR, tool="approve_payment", business_date=business_date))
        releaser = next(o for o in operators if o != pay["maker_id"])
        release = reference_verdict("release_payment", args, build_snapshot(
            pay, approvers, releaser, tool="release_payment", business_date=business_date))
        rows.append({"payment_id": pid, "amount": pay["amount"], "rail": pay["rail"],
                     "four_eyes_required": pay["amount"] >= FOUR_EYES_USD,
                     "checkers_recorded": [a["approver_id"] for a in pay["approvals"]],
                     "agent_approve": outcome(agent), "release_by": releaser, "release": outcome(release)})
    return rows


# ------------------------------------------------------------------- act 5: AML


def aml_review_request(alert_id: str, narrative: str | None = None) -> tuple[EvidencePack, ReviewRequest]:
    """Lab 46's triage and evidence, with any draft narrative checked against the evidence."""
    evidence = build_evidence(triage_alert(alert_id))
    text = narrative if narrative is not None else template_narrative(evidence)
    _, unknown, uncited = check_grounding(text, evidence)
    grounding = "ok" if not unknown and not uncited else f"unknown={unknown} uncited={uncited}"
    return evidence, ReviewRequest(alert_id=alert_id, required_level=evidence.triage.approval_level,
                                   narrative=text, facts=evidence.facts, grounding=grounding)


def human_decisions(request: ReviewRequest, decisions: list[AnalystDecision]) -> list[CaseOutcome]:
    """Apply each human decision in turn through lab 46's authority check."""
    return [decide(request, d) for d in decisions]


def sar_alert_expectation(alert_id: str) -> dict[str, Any]:
    """The D03 key, read only to check the workflow's required level afterwards."""
    exp = load_alert(alert_id)["expected"]
    return {"disposition": exp["disposition"], "approval_level": exp["approval_level"]}


# ---------------------------------------------------------- bounded model calls


def not_made(reason: str, *, attempted: bool = False) -> dict[str, Any]:
    """The explicit state of a draft that was not made.

    ``attempted=False`` (offline rehearsal, or the budget refused before sending) means
    no request left the machine and the cost is zero. ``attempted=True`` (an error after
    transmission began) means the usage is unknown and the reservation stays in the guard.
    """
    return {"made": False, "reason": reason, "usage": "unknown_reserved" if attempted else "none",
            "model": None, "stop_reason": None, "text": "", "citations": [],
            "input_tokens": None if attempted else 0, "output_tokens": None if attempted else 0}


def cited_draft(client: Any, spec: ModelSpec, guard: BudgetGuard, blocks: list[dict[str, Any]],
                instruction: str, *, max_tokens: int | None = None, projected_input: int = 6000,
                require_citations: bool = False, sar_narrative: bool = False) -> dict[str, Any]:
    """One Messages call over search_result blocks with citations; no retries, budget first.

    The worst-case cost is reserved in the guard before transmission. On success the
    reservation is replaced by the reported usage, even if the draft is incomplete.
    Transport failures keep the reservation because a timeout can still be billed.
    The hold note needs native source citations. The SAR has a separate check for
    transaction IDs in its text. An explicit max_tokens can further restrict the
    total allowance, including thinking.
    """
    if getattr(client, "max_retries", None) != 0:
        raise ValueError("disable SDK retries so each attempt is budgeted")
    answer_tokens = 1_024
    allowance = output_cap(spec, answer_tokens)
    if require_citations or sar_narrative:
        # Both the cited hold note and the SAR hit 1,024 tokens with thinking
        # disabled on Haiku. Allow headroom once before applying the limits.
        allowance = max(allowance, answer_tokens + ADAPTIVE_HEADROOM_TOKENS)
    cap = OtpmPacer.cap(spec, allowance)
    if max_tokens is not None:
        if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens <= 0:
            raise ValueError("max_tokens must be a positive integer")
        cap = min(cap, max_tokens)
    guard.check_before_request(spec, projected_input, cap)
    reserved = estimate_usd(spec, projected_input, cap)
    guard.usage.requests += 1
    guard.usage.usd += reserved
    try:
        msg = client.messages.create(
            model=spec.deployment, max_tokens=cap, **thinking_off(spec),
            messages=[{"role": "user", "content": [*blocks, {"type": "text", "text": instruction}]}])
    except Exception as exc:
        exc.add_note(f"[capstone] USD {reserved:.6f} stays reserved; actual usage is unknown")
        raise
    guard.usage.requests -= 1  # record() counts the request again with its real usage
    guard.usage.usd -= reserved
    guard.record(spec, msg.usage)
    parts = [block for block in msg.content if block.type == "text"]
    text = "".join(block.text for block in parts)
    if require_citations:
        # A hold note can span several native citation blocks. Cut the joined
        # reply at a reviewer heading, even when the heading spans two blocks.
        aside = re.search(
            r"(?im)^[ \t>*_#-]*(?:note for (?:you|the reviewer)|reviewer(?:'s)? note|not for the file)\b",
            text,
        )
        if aside:
            text = text[:aside.start()].rstrip()
    cites = []
    offset = 0
    for block in parts:
        if offset >= len(text):
            break  # citations on a separate reviewer comment cannot support the file note
        offset += len(block.text)
        for c in getattr(block, "citations", None) or []:
            cites.append({"source": getattr(c, "source", None), "title": getattr(c, "title", None)})
    draft = {"made": True, "usage": "reported", "model": msg.model, "stop_reason": msg.stop_reason,
             "text": text, "citations": cites, "input_tokens": msg.usage.input_tokens,
             "output_tokens": msg.usage.output_tokens}
    if msg.stop_reason != "end_turn":
        reason = f"stop_reason={msg.stop_reason}"
    elif not draft["text"].strip():
        reason = "no visible text"
    elif require_citations and not citations_known(draft, blocks):
        reason = "missing or unknown policy citation"
    else:
        return draft
    # Keep the receipt, but never send partial text on for a decision.
    return {**draft, "made": False, "reason": f"INCOMPLETE draft ({reason})", "text": "", "citations": []}


def citations_known(draft: dict[str, Any], blocks: list[dict[str, Any]]) -> bool:
    """Every returned citation must name one of the supplied sources, and there must be one."""
    sources = {b["source"] for b in blocks}
    return bool(draft["citations"]) and all(c["source"] in sources for c in draft["citations"])


# ------------------------------------------------------- act 6: examiner pack


def prior_evidence(root: Path | None = None) -> list[dict[str, Any]]:
    """Which earlier labs left local evidence. Missing evidence stays visible as missing."""
    base = (root or repo_root()).resolve()
    out: list[dict[str, Any]] = []
    for lab, rel in PRIOR_EVIDENCE.items():
        path = base / rel
        if path.is_file():
            out.append({"lab": lab, "path": rel, "status": "present",
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        elif path.is_dir() and any(p.is_file() for p in path.rglob("*")):
            manifest = directory_manifest(path)
            out.append({"lab": lab, "path": rel, "status": "present", "files": len(manifest),
                        "sha256": digest(manifest)})
        else:
            out.append({"lab": lab, "path": rel, "status": "missing"})
    return out


def directory_manifest(path: Path) -> list[list[str]]:
    """Sorted ``[relative path, SHA-256]`` pairs for every file under ``path``.

    Its digest changes when any file is added, removed, renamed or edited.
    """
    return sorted([p.relative_to(path).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()]
                  for p in path.rglob("*") if p.is_file())


def governance_summary(agents: tuple[str, ...] = CASE_AGENTS) -> dict[str, Any]:
    findings = identity_findings(load_approver_directory())
    gaps = estate_identity_gaps()
    return {"approver_violations": [f for f in findings if f["severity"] == "violation"],
            "approver_controls": len([f for f in findings if f["severity"] == "control"]),
            "case_agent_gaps": {k: sorted(set(v) & set(agents)) for k, v in gaps.items()}}


def case_cost(agents: tuple[str, ...] = CASE_AGENTS, guard: BudgetGuard | None = None) -> dict[str, Any]:
    rows = [r for r in estate_cost_rows(load_dataset("agent_estate_cost")) if r["agent_id"] in agents]
    out: dict[str, Any] = {"d08_rows": rows, "d08_note": "synthetic historical token cost per case; not an invoice"}
    if guard is not None:
        out["this_run"] = {"requests": guard.usage.requests, "input_tokens": guard.usage.input_tokens,
                           "output_tokens": guard.usage.output_tokens, "estimated_usd": round(guard.usage.usd, 6)}
    return out


def examiner_pack(sections: dict[str, Any], *, generated_on: str | None = None) -> dict[str, Any]:
    """Assemble the pack with a digest per section, so later edits are detectable."""
    return {"pack": "meridian-front-door-to-examiner", "anchor": ANCHOR, "synthetic": True,
            "generated_on": generated_on or date.today().isoformat(),
            "sections": sections, "digests": {k: digest(v) for k, v in sections.items()},
            "statement": "Evidence and drafts for accountable human decisions. No payment, credit or SAR "
                         "decision was made by a model."}


# ----------------------------------------------------------- board export


def board_import(entries: dict[str, dict[str, Any]], *, exported_on: str,
                 root: Path | None = None) -> dict[str, Any]:
    """A readiness-style ``workshopImport`` envelope for the workshop board.

    Statuses stay ``not-reviewed``; ``suggestedStatus`` is for the room to accept or
    reject. Each entry is validated with the board's own rules before export.
    """
    tasks = catalog_mapping(root or repo_root())
    pillars: dict[str, Any] = {}
    for task_id, override in entries.items():
        if not _TASK_ID.match(task_id) or task_id not in tasks:
            raise ValueError(f"unknown board task {task_id!r}")
        errors = validate_override(override)
        if errors:
            raise ValueError(f"{task_id}: {'; '.join(errors)}")
        pillars.setdefault(tasks[task_id]["pillar"], {"taskOverrides": {}})["taskOverrides"][task_id] = override
    return {"workshopImport": {"metadata": {"formatVersion": "1.0", "exportDate": exported_on,
                                            "source": "fsi-workshop capstone 62"},
                               "configuration": {"pillars": pillars}}}


def board_length(text: str) -> int:
    """Length as the board measures it: sanitizeText, then JavaScript UTF-16 code units."""
    clean = _BOARD_STRIP.sub("", text.replace("\r\n", "\n").replace("\r", "\n"))
    clean = clean.strip().strip("\ufeff").strip()
    return len(clean.encode("utf-16-le")) // 2


def validate_override(raw: dict[str, Any]) -> list[str]:
    errors = [f"unknown field {k!r}" for k in raw if k not in BOARD_FIELDS]
    for k in ("status", "suggestedStatus"):
        if k in raw and raw[k] not in BOARD_STATUSES:
            errors.append(f"{k} {raw[k]!r} is not a board status")
    if raw.get("status", "not-reviewed") != "not-reviewed":
        errors.append("the capstone never sets a reviewed status; use suggestedStatus")
    for k, limit in (("notes", NOTES_MAX), ("owner", FIELD_MAX), ("evidence", EVIDENCE_MAX)):
        if k in raw and (not isinstance(raw[k], str) or board_length(raw[k]) > limit):
            errors.append(f"{k} must be text of at most {limit} characters")
    if "targetDate" in raw:
        value = raw["targetDate"]
        try:
            ok = isinstance(value, str) and bool(_DATE.match(value)) and date.fromisoformat(value).isoformat() == value
        except ValueError:
            ok = False
        if not ok:
            errors.append("targetDate must be YYYY-MM-DD")
    return errors

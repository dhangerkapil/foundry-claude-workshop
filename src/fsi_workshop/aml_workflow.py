"""AML alert to SAR draft workflow with a human decision and checkpoints (notebook 46).

Written against the installed ``agent-framework-core`` 1.27.0 workflow API
(``WorkflowBuilder``, ``Executor`` with ``handler`` / ``response_handler``,
``WorkflowContext.request_info`` and ``FileCheckpointStorage``). No sample code
is copied; the pattern (deterministic triage and evidence, a model-drafted
narrative, an accountable human decision before anything is released) follows
the D03 dataset's own approval levels.

The graph is ``triage -> evidence -> draft -> analyst_review``:

* ``triage`` reads the D03 alert and its typology (deterministic).
* ``evidence`` pulls the flagged transactions and computes the facts
  (deterministic, so every number in the draft can be traced to a row).
* ``draft`` writes the SAR narrative: with Claude when a client is given,
  otherwise from a fixed template. Every transaction id the draft cites is
  checked against the evidence pack; uncited or invented ids are flagged.
* ``analyst_review`` pauses the workflow with a ``request_info`` request. The
  run stops in ``IDLE_WITH_PENDING_REQUESTS``, a checkpoint is written, and a
  new workflow instance resumes from it with the analyst's decision. A
  decision above the reviewer's authority is refused, not released.

Nothing is filed anywhere: the output is a decision record for the case file.
"""

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Never

from fsi_workshop.config import repo_root

D03_ALERTS = Path("data/synthetic/aml_alerts_cases.jsonl")
D03_TYPOLOGIES = Path("data/synthetic/aml_typologies.json")
D03_TRANSACTIONS = Path("data/synthetic/accounts_transactions.jsonl")
WORKFLOW_NAME = "meridian-aml-sar-draft"
CHECKPOINT_DIR = Path(".artifacts/46-aml-sar")

# Authority ladder from D03 ``approval_levels``: a role may decide anything at
# or below its own level.
AUTHORITY = {"analyst": 1, "senior_analyst": 2, "bsa_officer": 3}
DECISIONS = ("approve", "return", "escalate")

SAR_INSTRUCTIONS = (
    "You draft Suspicious Activity Report narratives for Meridian Bank BSA/AML investigators. "
    "Use only the facts in the evidence pack. Cover who, what, when, where, why and how in "
    "under 180 words. Cite every transaction you rely on by its id in square brackets, for "
    "example [TXN-26-000173]. Do not state that a SAR has been or will be filed, and do not "
    "recommend a disposition: the investigator and the BSA officer decide."
)

TXN_ID = re.compile(r"TXN-\d{2}-\d{6}")


# --- messages that travel along the edges (all plain dataclasses, checkpointable) ---

@dataclass
class AlertRef:
    alert_id: str


@dataclass
class Triage:
    alert_id: str
    customer_name: str
    rule_id: str
    typology: str
    typology_name: str
    score: float
    red_flags: list[str]
    approval_level: str


@dataclass
class EvidencePack:
    triage: Triage
    transaction_ids: list[str]
    facts: list[str]
    lookback: dict[str, str]


@dataclass
class SarDraft:
    evidence: EvidencePack
    narrative: str
    drafted_by: str
    cited_ids: list[str]
    unknown_ids: list[str]
    uncited_ids: list[str]


@dataclass
class ReviewRequest:
    """What the investigator sees when the workflow pauses."""

    alert_id: str
    required_level: str
    narrative: str
    facts: list[str]
    grounding: str


@dataclass
class AnalystDecision:
    decision: str  # approve | return | escalate
    reviewer: str
    reviewer_level: str
    rationale: str


@dataclass
class CaseOutcome:
    alert_id: str
    status: str  # released_to_case_file | returned_for_rework | escalated | refused
    decision: AnalystDecision
    narrative: str
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


CHECKPOINT_TYPES = [f"{__name__}:{cls.__name__}" for cls in (
    AlertRef, Triage, EvidencePack, SarDraft, ReviewRequest, AnalystDecision, CaseOutcome)]


# --- deterministic data access ---

def _jsonl(path: Path) -> list[dict[str, Any]]:
    with (repo_root() / path).open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_alert(alert_id: str) -> dict[str, Any]:
    for row in _jsonl(D03_ALERTS):
        if row["alert_id"] == alert_id:
            return row
    raise KeyError(f"No D03 alert {alert_id!r}")


def load_typology(rule_id: str) -> dict[str, Any]:
    data = json.loads((repo_root() / D03_TYPOLOGIES).read_text(encoding="utf-8"))
    for typ in data["typologies"]:
        if typ["rule"].startswith(rule_id + ":"):
            return typ
    raise KeyError(f"No typology for rule {rule_id!r}")


def load_transactions(ids: list[str]) -> list[dict[str, Any]]:
    wanted = set(ids)
    rows = [r for r in _jsonl(D03_TRANSACTIONS) if r.get("transaction_id") in wanted]
    return sorted(rows, key=lambda r: r["booked_at"])


def triage_alert(alert_id: str) -> Triage:
    alert = load_alert(alert_id)
    typ = load_typology(alert["rule_id"])
    return Triage(
        alert_id=alert_id,
        customer_name=alert["customer_name"],
        rule_id=alert["rule_id"],
        typology=typ["typology"],
        typology_name=typ["name"],
        score=float(alert["score"]),
        red_flags=list(typ["red_flags"]),
        approval_level=alert["expected"]["approval_level"],
    )


def build_evidence(triage: Triage) -> EvidencePack:
    alert = load_alert(triage.alert_id)
    txns = load_transactions(alert["transaction_ids"])
    amounts = [float(t["amount"]) for t in txns]
    places = sorted({(t.get("location") or {}).get("name") or t.get("channel", "?") for t in txns})
    facts = [alert["summary"]]
    if txns:
        facts.append(
            f"{len(txns)} transactions from {txns[0]['booked_at'][:10]} to {txns[-1]['booked_at'][:10]}, "
            f"between ${min(amounts):,.2f} and ${max(amounts):,.2f}, total ${sum(amounts):,.2f}."
        )
        facts.append(f"Locations or channels: {', '.join(places)}.")
        ctr = [t["transaction_id"] for t in txns if t.get("ctr_reference")]
        facts.append(f"CTR filed for {len(ctr)} of {len(txns)} transactions.")
    facts += [f"[{t['transaction_id']}] {t['booked_at'][:10]} {t['direction']} ${float(t['amount']):,.2f} "
              f"{t['channel']} at {(t.get('location') or {}).get('name') or 'n/a'}" for t in txns]
    return EvidencePack(triage=triage, transaction_ids=[t["transaction_id"] for t in txns],
                        facts=facts, lookback=dict(alert["lookback"]))


def template_narrative(ev: EvidencePack) -> str:
    """Deterministic draft used without a model (and as the checkpoint demo path)."""
    t = ev.triage
    cites = " ".join(f"[{i}]" for i in ev.transaction_ids)
    return (
        f"Subject: {t.customer_name}. Alert {t.alert_id} ({t.rule_id}, {t.typology_name}) fired with "
        f"score {t.score:.2f} for the review period {ev.lookback['from']} to {ev.lookback['to']}. "
        f"{ev.facts[0]} {ev.facts[1] if len(ev.facts) > 1 else ''} Red flags: {'; '.join(t.red_flags)}. "
        f"Supporting transactions: {cites}."
    )


def check_grounding(narrative: str, evidence: EvidencePack) -> tuple[list[str], list[str], list[str]]:
    """Return (cited ids, ids not in the evidence, evidence ids never cited)."""
    cited = sorted(set(TXN_ID.findall(narrative)))
    known = set(evidence.transaction_ids)
    return cited, sorted(set(cited) - known), sorted(known - set(cited))


def decide(request: ReviewRequest, decision: AnalystDecision) -> CaseOutcome:
    """Apply the human decision. Authority is checked here, in code."""
    notes: list[str] = []
    if decision.decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}, got {decision.decision!r}")
    if decision.reviewer_level not in AUTHORITY:
        raise ValueError(f"unknown reviewer level {decision.reviewer_level!r}")
    if decision.decision == "approve":
        if AUTHORITY[decision.reviewer_level] < AUTHORITY[request.required_level]:
            notes.append(f"{decision.reviewer_level} cannot approve; {request.required_level} required.")
            status = "refused"
        elif request.grounding != "ok":
            notes.append(f"grounding check failed: {request.grounding}")
            status = "refused"
        else:
            status = "released_to_case_file"
    elif decision.decision == "return":
        status = "returned_for_rework"
    else:
        status = "escalated"
    return CaseOutcome(alert_id=request.alert_id, status=status, decision=decision,
                       narrative=request.narrative, notes=notes)


# --- the workflow ---

def build_workflow(*, agent: Any | None = None, storage: Any | None = None) -> Any:
    """Build the four-step workflow. ``agent`` drafts with Claude; ``None`` uses the template."""
    from agent_framework import (
        Executor,
        WorkflowBuilder,
        WorkflowContext,
        handler,
        response_handler,
    )

    class TriageStep(Executor):
        @handler(input=AlertRef, output=Triage)
        async def run(self, msg, ctx: WorkflowContext[Triage]) -> None:
            await ctx.send_message(triage_alert(msg.alert_id))

    class EvidenceStep(Executor):
        @handler(input=Triage, output=EvidencePack)
        async def run(self, msg, ctx: WorkflowContext[EvidencePack]) -> None:
            await ctx.send_message(build_evidence(msg))

    class DraftStep(Executor):
        @handler(input=EvidencePack, output=SarDraft)
        async def run(self, ev, ctx: WorkflowContext[SarDraft]) -> None:
            if agent is None:
                narrative, by = template_narrative(ev), "template"
            else:
                prompt = "Evidence pack:\n" + "\n".join(ev.facts) + "\nRed flags: " + "; ".join(ev.triage.red_flags)
                narrative, by = (await agent.run(prompt)).text, "claude"
            cited, unknown, uncited = check_grounding(narrative, ev)
            await ctx.send_message(SarDraft(ev, narrative, by, cited, unknown, uncited))

    class AnalystReview(Executor):
        @handler(input=SarDraft)
        async def run(self, draft, ctx: WorkflowContext) -> None:
            grounding = "ok"
            if draft.unknown_ids:
                grounding = f"cites ids not in evidence: {', '.join(draft.unknown_ids)}"
            elif not draft.cited_ids:
                grounding = "cites no transactions"
            await ctx.request_info(
                ReviewRequest(draft.evidence.triage.alert_id, draft.evidence.triage.approval_level,
                              draft.narrative, draft.evidence.facts[:4], grounding),
                AnalystDecision,
                request_id=f"review-{draft.evidence.triage.alert_id}",
            )

        @response_handler(request=ReviewRequest, response=AnalystDecision, workflow_output=CaseOutcome)
        async def on_decision(self, request, decision, ctx: WorkflowContext[Never, CaseOutcome]) -> None:
            await ctx.yield_output(decide(request, decision))

    triage, evidence, draft, review = (TriageStep("triage"), EvidenceStep("evidence"),
                                       DraftStep("draft"), AnalystReview("analyst_review"))
    return (
        WorkflowBuilder(name=WORKFLOW_NAME, start_executor=triage, checkpoint_storage=storage)
        .add_edge(triage, evidence)
        .add_edge(evidence, draft)
        .add_edge(draft, review)
        .build()
    )


def fresh_checkpoint_dir(label: str, base: Path | None = None) -> Path:
    """A new, empty checkpoint folder for one run: ``<base>/<label>-<UTC stamp>``.

    Each run gets its own folder instead of clearing an old one, so the no-delete
    policy holds and earlier checkpoints stay available to inspect. Remove
    ``.artifacts/46-aml-sar/`` by hand when done (docs/delivery/cleanup.md).
    """
    from datetime import UTC, datetime

    root = base or repo_root() / CHECKPOINT_DIR
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    path = root / f"{label}-{stamp}"
    path.mkdir(parents=True, exist_ok=False)
    return path


def checkpoint_storage(path: Path | None = None) -> Any:
    from agent_framework import FileCheckpointStorage

    return FileCheckpointStorage(path or repo_root() / CHECKPOINT_DIR, allowed_checkpoint_types=CHECKPOINT_TYPES)


def sar_agent(client: Any, ledger: Any, *, answer_tokens: int = 500) -> Any:
    """A tool-free Claude agent for the narrative, with the budget chat middleware.

    Thinking is turned off where the model allows it, and the cap leaves room
    for any thinking it can still emit (``fsi_workshop.thinking``).
    """
    from agent_framework import Agent

    from fsi_workshop.af_claude import budget_chat_middleware, claude_chat_options

    options = claude_chat_options(ledger.spec, answer_tokens)
    return Agent(client, SAR_INSTRUCTIONS, name="meridian-sar-drafter",
                 default_options=options,
                 middleware=[budget_chat_middleware(ledger, projected_output=options["max_tokens"])])

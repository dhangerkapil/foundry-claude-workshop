"""Offline tests for the notebook 46 AML-to-SAR workflow (no model, no network)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

pytest.importorskip("agent_framework")

from fsi_workshop import aml_workflow as wf  # noqa: E402

ALERT = "AML-2026-5001"  # structuring, approval level bsa_officer


def test_triage_and_evidence_are_deterministic() -> None:
    triage = wf.triage_alert(ALERT)
    assert triage.typology == "structuring"
    assert triage.approval_level == "bsa_officer"
    ev = wf.build_evidence(triage)
    assert len(ev.transaction_ids) == 8
    assert "total $76,750.00" in ev.facts[1]
    assert "CTR filed for 0 of 8" in ev.facts[3]


def test_grounding_flags_invented_and_uncited_ids() -> None:
    ev = wf.build_evidence(wf.triage_alert(ALERT))
    cited, unknown, uncited = wf.check_grounding(f"[{ev.transaction_ids[0]}] [TXN-26-999999]", ev)
    assert unknown == ["TXN-26-999999"]
    assert len(uncited) == 7 and ev.transaction_ids[0] in cited


@pytest.mark.parametrize(("level", "status"), [
    ("analyst", "refused"), ("senior_analyst", "refused"), ("bsa_officer", "released_to_case_file")])
def test_authority_is_enforced_in_code(level: str, status: str) -> None:
    req = wf.ReviewRequest(ALERT, "bsa_officer", "text [TXN-26-000173]", [], "ok")
    out = wf.decide(req, wf.AnalystDecision("approve", "A. Reviewer", level, "facts support"))
    assert out.status == status


def test_ungrounded_draft_cannot_be_approved() -> None:
    req = wf.ReviewRequest(ALERT, "analyst", "text", [], "cites no transactions")
    out = wf.decide(req, wf.AnalystDecision("approve", "B", "bsa_officer", "ok"))
    assert out.status == "refused"


def test_pause_checkpoint_and_resume_in_a_new_instance(tmp_path) -> None:
    async def scenario():
        storage = wf.checkpoint_storage(tmp_path)
        first = await wf.build_workflow(storage=storage).run(wf.AlertRef(ALERT))
        assert first.get_final_state().value == "IDLE_WITH_PENDING_REQUESTS"
        [req] = first.get_request_info_events()
        assert req.request_id == f"review-{ALERT}"
        assert req.data.grounding == "ok"
        latest = await storage.get_latest(workflow_name=wf.WORKFLOW_NAME)
        assert latest is not None and latest.pending_request_info_events

        # A new workflow object (as after a kernel restart) resumes from the file checkpoint.
        decision = wf.AnalystDecision("approve", "C. Officer", "bsa_officer", "structuring facts support a SAR")
        second = await wf.build_workflow(storage=storage).run(
            checkpoint_id=latest.checkpoint_id, responses={req.request_id: decision})
        return second.get_outputs()

    [outcome] = asyncio.run(scenario())
    assert outcome.status == "released_to_case_file"
    assert outcome.decision.reviewer_level == "bsa_officer"


def test_fresh_checkpoint_dir_is_new_and_empty(tmp_path: Path) -> None:
    first = wf.fresh_checkpoint_dir("template", base=tmp_path)
    second = wf.fresh_checkpoint_dir("template", base=tmp_path)
    assert first != second
    assert first.is_dir() and not any(first.iterdir())
    assert first.name.startswith("template-")

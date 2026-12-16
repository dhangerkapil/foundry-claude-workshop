"""Offline tests for notebook 62 (capstone). No model and no network."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from fsi_workshop import capstone as cap
from fsi_workshop.aml_workflow import AnalystDecision
from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.config import ModelSpec


def _spec() -> ModelSpec:
    return ModelSpec(deployment="claude-haiku-5-5", model_id="claude-haiku-5-5",
                     input_cost_per_mtok=1.0, output_cost_per_mtok=5.0)


def test_anchor_and_crosswalk_are_synthetic_and_ordered() -> None:
    customer = cap.anchor_customer()
    links = cap.anchor_links()
    assert customer["display_name"] == "Tidewater Provisions LLC"
    assert [r["story_act"] for r in links] == sorted(r["story_act"] for r in links)
    assert cap.linked_ids(links, "loan_packet") == ["LP-2026-0001"]
    assert cap.linked_ids(links, "aml_alert") == ["AML-2026-5001"]


def test_onboarding_screen_is_below_threshold_and_agrees_with_key() -> None:
    result = cap.onboarding_screen(cap.anchor_customer())
    assert result["screen"]["best_entry_id"] == "WL-0004"
    assert result["screen"]["potential_match"] is False
    assert result["agrees_with_answer_key"] is True


def test_credit_route_holds_under_cp8_from_inputs() -> None:
    credit = cap.credit_route("LP-2026-0001", "MFG-C-10001")
    assert credit["route"] == "hold_financial_crime_review"
    assert credit["open_cases"][0]["case_id"] == "CASE-2026-0301"
    assert credit["agrees_with_answer_key"] is True


def test_credit_route_continues_without_open_case(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cap, "open_aml_cases", lambda _cid: [])
    credit = cap.credit_route("LP-2026-0001", "MFG-C-10001")
    assert credit["route"] == "continue_policy_checks"
    assert credit["agrees_with_answer_key"] is False


def test_policy_blocks_use_lab41_validator_and_cite_sections() -> None:
    blocks = cap.policy_blocks({"loan_packets/credit_policy.md": ["CP-8"],
                                "policy_corpus/POL-PAY-001_v2.0.md": ["2"]})
    assert [b["source"] for b in blocks] == ["synthetic-policy/credit_policy.md#CP-8",
                                             "synthetic-policy/POL-PAY-001_v2.0.md#2"]
    assert all(b["type"] == "search_result" and b["citations"] == {"enabled": True} for b in blocks)
    assert "Financial Crime Compliance" in blocks[0]["content"][0]["text"]
    assert "CP-9" not in blocks[0]["content"][0]["text"]


@pytest.mark.parametrize("spec", [{"../README.md": ["x"]}, {"loan_packets/credit_policy.md": ["CP-99"]}])
def test_policy_sections_reject_escape_and_unknown_section(spec: dict[str, list[str]]) -> None:
    with pytest.raises(ValueError):
        cap.policy_sections(spec)


def test_payment_replay_applies_four_eyes_and_never_lets_agent_approve() -> None:
    rows = cap.payment_reviews("MFG-C-10001")
    assert [r["payment_id"] for r in rows] == ["PAY-2026-120003", "PAY-2026-120045", "PAY-2026-120052"]
    assert all(r["agent_approve"] == "agent_never_approves" for r in rows)
    assert [r["four_eyes_required"] for r in rows] == [True, True, False]
    assert all(r["release"] == "allow" and r["release_by"] != "" for r in rows)


def test_sar_grounding_and_human_authority() -> None:
    _, request = cap.aml_review_request("AML-2026-5001")
    assert request.grounding == "ok" and request.required_level == "bsa_officer"
    outcomes = cap.human_decisions(request, [
        AnalystDecision("approve", "a", "analyst", "x"),
        AnalystDecision("approve", "b", "bsa_officer", "y")])
    assert [o.status for o in outcomes] == ["refused", "released_to_case_file"]
    assert cap.sar_alert_expectation("AML-2026-5001")["approval_level"] == "bsa_officer"


def test_ungrounded_narrative_is_refused_even_for_bsa_officer() -> None:
    _, request = cap.aml_review_request("AML-2026-5001", "Deposits [TXN-26-999999] look odd.")
    assert request.grounding != "ok"
    outcome = cap.human_decisions(request, [AnalystDecision("approve", "b", "bsa_officer", "y")])[0]
    assert outcome.status == "refused"


class _Client:
    max_retries = 0

    def __init__(self, citations: list[object]) -> None:
        usage = SimpleNamespace(input_tokens=100, output_tokens=20)
        block = SimpleNamespace(type="text", text="Held under CP-8.", citations=citations)
        self.reply = SimpleNamespace(model="claude-haiku-5-5", stop_reason="end_turn", content=[block], usage=usage)
        self.calls: list[dict[str, object]] = []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs: object) -> object:
        self.calls.append(kwargs)
        return self.reply


def test_cited_draft_budgets_records_usage_and_checks_citations() -> None:
    blocks = cap.policy_blocks({"loan_packets/credit_policy.md": ["CP-8"]})
    good = _Client([SimpleNamespace(source="synthetic-policy/credit_policy.md#CP-8", title="t")])
    guard = BudgetGuard(max_usd=0.05, max_requests=2)
    draft = cap.cited_draft(good, _spec(), guard, blocks, "Explain.")
    assert guard.usage.requests == 1 and guard.usage.input_tokens == 100
    assert "temperature" not in good.calls[0]
    assert cap.citations_known(draft, blocks)
    bad = _Client([SimpleNamespace(source="https://example.invalid", title="t")])
    assert not cap.citations_known(cap.cited_draft(bad, _spec(), guard, blocks, "Explain."), blocks)
    assert not cap.citations_known({"citations": []}, blocks)
    with pytest.raises(BudgetExceeded):
        cap.cited_draft(good, _spec(), guard, blocks, "Explain.")


def test_cited_draft_requires_disabled_retries() -> None:
    client = _Client([])
    client.max_retries = 2
    with pytest.raises(ValueError):
        cap.cited_draft(client, _spec(), BudgetGuard(), [], "x")


def test_prior_evidence_reports_missing_without_reading(tmp_path) -> None:
    (tmp_path / ".artifacts" / "60-cost-per-case").mkdir(parents=True)
    (tmp_path / ".artifacts" / "60-cost-per-case" / "receipt.json").write_text("{}", encoding="utf-8")
    rows = {r["lab"]: r for r in cap.prior_evidence(tmp_path)}
    assert rows["60 cost per case"]["status"] == "present" and len(rows["60 cost per case"]["sha256"]) == 64
    assert rows["53 traces and insights"]["status"] == "missing"


def test_examiner_pack_digests_detect_edits() -> None:
    pack = cap.examiner_pack({"a": {"x": 1}}, generated_on="2026-12-16")
    assert pack["digests"]["a"] == cap.digest({"x": 1}) != cap.digest({"x": 2})
    assert cap.governance_summary()["approver_violations"] == []
    assert {r["agent_id"] for r in cap.case_cost()["d08_rows"]} == set(cap.CASE_AGENTS)


def test_board_import_is_valid_and_strict() -> None:
    board = cap.board_import({"OPS-009": {"status": "not-reviewed", "suggestedStatus": "in-progress",
                                          "owner": "Model-risk lead", "targetDate": "2027-01-29", "notes": "n"},
                              "ORC-006": {"status": "not-reviewed", "suggestedStatus": "follow-up"}},
                             exported_on="2026-12-16")
    env = board["workshopImport"]
    assert env["metadata"]["formatVersion"] == "1.0"
    assert set(env["configuration"]["pillars"]) == {"operate-cost", "frameworks-orchestration"}
    for bad in ({"status": "completed"}, {"suggestedStatus": "done"}, {"owner": "x" * 201},
                {"targetDate": "2027-02-30"}, {"extra": 1}):
        with pytest.raises(ValueError):
            cap.board_import({"OPS-009": bad}, exported_on="2026-12-16")
    with pytest.raises(ValueError):
        cap.board_import({"ZZZ-999": {}}, exported_on="2026-12-16")

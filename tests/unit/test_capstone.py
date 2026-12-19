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
    closed = False

    def close(self) -> None:
        self.closed = True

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
    assert good.calls[0]["max_tokens"] == 1024 and good.calls[0]["thinking"] == {"type": "disabled"}
    assert "temperature" not in good.calls[0]
    assert cap.citations_known(draft, blocks)
    bad = _Client([SimpleNamespace(source="https://example.invalid", title="t")])
    assert not cap.citations_known(cap.cited_draft(bad, _spec(), guard, blocks, "Explain."), blocks)
    assert not cap.citations_known({"citations": []}, blocks)
    with pytest.raises(BudgetExceeded):
        cap.cited_draft(good, _spec(), guard, blocks, "Explain.")


@pytest.mark.parametrize("source", [None, "synthetic-policy/credit_policy.md#CP-99"])
def test_hold_note_requires_a_native_citation_to_a_supplied_source(source) -> None:
    blocks = cap.policy_blocks({"loan_packets/credit_policy.md": ["CP-8"]})
    client = _Client([] if source is None else [SimpleNamespace(source=source)])
    guard = BudgetGuard()
    draft = cap.cited_draft(client, _spec(), guard, blocks, "Explain.", require_citations=True)
    assert not draft["made"] and "missing or unknown policy citation" in draft["reason"]
    assert draft["text"] == "" and not cap.citations_known(draft, blocks)
    assert draft["usage"] == "reported" and guard.usage.output_tokens == 20


@pytest.mark.parametrize("stop,text", [("end_turn", "  "), ("tool_use", "partial"), (None, "partial")])
def test_incomplete_drafts_keep_usage_but_never_supply_text_or_citations(stop, text) -> None:
    client = _Client([SimpleNamespace(source="policy")])
    client.reply.stop_reason = stop
    client.reply.content[0].text = text
    guard = BudgetGuard()
    draft = cap.cited_draft(client, _spec(), guard, [{"source": "policy"}], "Explain.")
    assert not draft["made"] and "INCOMPLETE" in draft["reason"] and draft["stop_reason"] == stop
    assert not draft["text"] and not draft["citations"]
    assert draft["output_tokens"] == guard.usage.output_tokens == 20
    assert len(client.calls) == guard.usage.requests == 1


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


# ----------------------------------------------------------- round 2 fixes

def test_directory_receipts_are_hashed_by_manifest(tmp_path) -> None:
    folder = tmp_path / ".artifacts" / "56-release-gate"
    folder.mkdir(parents=True)
    (folder / "result.json").write_text('{"result":"passed"}', encoding="utf-8")
    before = {r["lab"]: r for r in cap.prior_evidence(tmp_path)}["56 release gate"]
    (folder / "result.json").write_text('{"result":"failed"}', encoding="utf-8")
    after = {r["lab"]: r for r in cap.prior_evidence(tmp_path)}["56 release gate"]
    assert before["files"] == after["files"] == 1
    assert len(before["sha256"]) == 64 and before["sha256"] != after["sha256"]
    assert cap.digest([before]) != cap.digest([after])


class _Failing(_Client):
    """Raises a transport error on the listed call numbers (1-based), as a timeout would."""

    def __init__(self, fail_on: set[int]) -> None:
        super().__init__([])
        self.fail_on = fail_on

    def _create(self, **kwargs: object) -> object:
        import httpx
        from anthropic import APIConnectionError

        self.calls.append(kwargs)
        if len(self.calls) in self.fail_on:
            raise APIConnectionError(request=httpx.Request("POST", "https://example.invalid"))
        return self.reply


def _priced() -> ModelSpec:
    return ModelSpec(deployment="claude-haiku-5-5", model_id="claude-haiku-5-5",
                     input_cost_per_mtok=5.0, output_cost_per_mtok=25.0)


def test_draft_reserves_the_otpm_clamped_thinking_cap_before_send() -> None:
    model = _spec().model_copy(update={"model_id": "claude-opus-5-5", "otpm": 2000})
    client = _Client([])
    guard = BudgetGuard(max_usd=cap.estimate_usd(model, 6000, 1999))
    with pytest.raises(BudgetExceeded):
        cap.cited_draft(client, model, guard, [], "x")
    assert not client.calls
    guard.max_usd = cap.estimate_usd(model, 6000, 2000)
    cap.cited_draft(client, model, guard, [], "x")
    assert client.calls[0]["max_tokens"] == 2000 and "thinking" not in client.calls[0]


def test_sar_reserves_headroom_after_thinking_only_response() -> None:
    # J853 on 17 Dec: 1,707 input, 1,024 output, all thinking. This is
    # a lower bound on the total required, not a completed draft.
    model = _spec().model_copy(update={"otpm": 8000})
    client = _Client([])
    client.reply.content = [SimpleNamespace(type="thinking")]
    client.reply.usage = SimpleNamespace(input_tokens=1707, output_tokens=1024,
                                         output_tokens_details=SimpleNamespace(thinking_tokens=1024))
    client.reply.stop_reason = "max_tokens"
    guard = BudgetGuard(max_usd=cap.estimate_usd(model, 6000, 3071))
    with pytest.raises(BudgetExceeded):
        cap.cited_draft(client, model, guard, [], "SAR", sar_narrative=True)
    assert not client.calls
    guard.max_usd = cap.estimate_usd(model, 6000, 3072)
    draft = cap.cited_draft(client, model, guard, [], "SAR", sar_narrative=True)
    assert client.calls[0]["max_tokens"] == 3072
    assert not draft["made"] and draft["text"] == "" and draft["stop_reason"] == "max_tokens"
    assert guard.usage.output_tokens == 1024 and guard.usage.input_tokens == 1707
    assert guard.usage.usd == pytest.approx(cap.estimate_usd(model, 1707, 1024))


def test_hold_note_reserves_thinking_headroom_and_rejects_truncation() -> None:
    model = _spec().model_copy(update={"otpm": 8000})
    client = _Client([])
    client.reply.content = [SimpleNamespace(type="thinking")]
    client.reply.stop_reason = "max_tokens"
    client.reply.usage = SimpleNamespace(input_tokens=1300, output_tokens=1024,
                                         output_tokens_details=SimpleNamespace(thinking_tokens=947))
    guard = BudgetGuard(max_usd=cap.estimate_usd(model, 6000, 3071))
    with pytest.raises(BudgetExceeded):
        cap.cited_draft(client, model, guard, [], "Hold", require_citations=True)
    assert not client.calls
    guard.max_usd = cap.estimate_usd(model, 6000, 3072)
    draft = cap.cited_draft(client, model, guard, [], "Hold", require_citations=True)
    assert client.calls[0]["max_tokens"] == 3072
    assert not draft["made"] and not draft["text"] and not draft["citations"]
    assert draft["stop_reason"] == "max_tokens" and guard.usage.requests == 1
    assert guard.usage.usd == pytest.approx(cap.estimate_usd(model, 1300, 1024))


@pytest.mark.parametrize("options", [{"sar_narrative": True}, {"require_citations": True}])
@pytest.mark.parametrize("otpm,limit,expected", [(2000, None, 2000), (8000, 400, 400)])
def test_drafts_respect_deployment_and_caller_limits(options, otpm, limit, expected) -> None:
    client = _Client([])
    model = _spec().model_copy(update={"otpm": otpm})
    cap.cited_draft(client, model, BudgetGuard(), [], "Draft", max_tokens=limit, **options)
    assert client.calls[0]["max_tokens"] == expected


def test_failed_transmission_keeps_its_reservation() -> None:
    guard = BudgetGuard(max_usd=0.05, max_requests=2)
    client = _Failing({1})
    # At these high fixture prices the new default costs more than the entire run.
    with pytest.raises(BudgetExceeded):
        cap.cited_draft(client, _priced(), guard, [], "x")
    assert not client.calls and guard.usage.requests == 0
    with pytest.raises(Exception) as info:
        cap.cited_draft(client, _priced(), guard, [], "x", max_tokens=400)
    assert any("stays reserved" in n for n in getattr(info.value, "__notes__", []))
    assert client.calls[0]["max_tokens"] == 400
    assert guard.usage.requests == 1 and guard.usage.usd == pytest.approx(0.04)
    # The same money cannot be reused: a second worst-case call would exceed USD 0.05.
    with pytest.raises(BudgetExceeded):
        cap.cited_draft(client, _priced(), guard, [], "x", max_tokens=400)
    assert len(client.calls) == 1


def test_successful_call_replaces_reservation_with_actual_usage() -> None:
    guard = BudgetGuard(max_usd=0.05, max_requests=2)
    cap.cited_draft(_Client([]), _priced(), guard, [], "x", max_tokens=400)
    assert guard.usage.requests == 1
    assert guard.usage.usd == pytest.approx((100 * 5.0 + 20 * 25.0) / 1_000_000)


def test_not_made_distinguishes_unknown_from_zero_usage() -> None:
    assert cap.not_made("offline")["usage"] == "none" and cap.not_made("offline")["input_tokens"] == 0
    sent = cap.not_made("timeout", attempted=True)
    assert sent["usage"] == "unknown_reserved" and sent["input_tokens"] is None and sent["made"] is False


def test_board_lengths_follow_the_board_utf16_rule() -> None:
    assert cap.board_length("\U0001F600" * 101) == 202
    assert cap.board_length(" a\r\n\u202e") == 1
    assert cap.validate_override({"owner": "\U0001F600" * 101})
    assert not cap.validate_override({"owner": "\U0001F600" * 100})
    assert not cap.validate_override({"owner": "x" * 200 + "\u0007\u2028"})


def _run_notebook(monkeypatch: pytest.MonkeyPatch, tmp_path, *, model_access: bool,
                  client: object | None) -> dict[str, object]:
    """Execute the built notebook 62 code cells in a fresh namespace, offline."""
    import json
    from pathlib import Path

    import fsi_workshop.clients as clients
    import fsi_workshop.config as config

    cfg = SimpleNamespace(foundry=None, role=lambda _name: _spec())  # Haiku-like prices
    monkeypatch.setattr(config, "get_config", lambda: (None, cfg))
    monkeypatch.setattr(clients, "build_client", lambda *_a, **_k: client)
    monkeypatch.setattr(cap, "ARTIFACT_DIR", tmp_path)
    nb = json.loads((Path(__file__).resolve().parents[2] / "18-capstone" /
                     "62-front-door-to-examiner.ipynb").read_text(encoding="utf-8"))
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    assert "MODEL_ACCESS = True" in cells[0]
    cells[0] = cells[0].replace("MODEL_ACCESS = True", f"MODEL_ACCESS = {model_access}", 1)
    namespace: dict[str, object] = {"__name__": "nb62"}
    for source in cells:
        exec(compile(source, "nb62", "exec"), namespace)  # noqa: S102 - our own generated notebook
    return namespace


def test_offline_rehearsal_runs_every_cell_and_writes_both_exports(monkeypatch, tmp_path) -> None:
    import json

    ns = _run_notebook(monkeypatch, tmp_path, model_access=False, client=None)
    pack = json.loads((tmp_path / "examiner-pack.json").read_text(encoding="utf-8"))
    board = json.loads((tmp_path / "board-import.json").read_text(encoding="utf-8"))
    sections = pack["sections"]
    assert sections["credit"]["hold_note"]["made"] is False
    assert sections["aml"]["draft_made"] is False and sections["aml"]["grounding"] == "ok"
    assert sections["aml"]["narrative_source"].startswith("template_draft_not_made")
    assert [d["status"] for d in sections["human_decisions"]] == ["refused", "released_to_case_file"]
    assert sections["negative_tests"][0]["status"] == "not_run"
    assert sections["cost"]["this_run"]["requests"] == 0
    ops = board["workshopImport"]["configuration"]["pillars"]["operate-cost"]["taskOverrides"]
    assert ops["OPS-009"]["notes"].startswith("Partial: not made: hold note, SAR draft.")
    assert ns["client"] is None


def test_failed_live_draft_is_recorded_and_the_run_continues(monkeypatch, tmp_path) -> None:
    import json

    client = _Failing({1, 3})  # hold note times out; SAR draft answers; probe times out
    ns = _run_notebook(monkeypatch, tmp_path, model_access=True, client=client)
    pack = json.loads((tmp_path / "examiner-pack.json").read_text(encoding="utf-8"))
    sections = pack["sections"]
    assert len(client.calls) == 3  # no retries anywhere
    assert sections["credit"]["hold_note"]["usage"] == "unknown_reserved"
    assert sections["aml"]["draft_made"] is True
    assert sections["aml"]["narrative_source"] == "template_after_failed_grounding"  # stub text has no ids
    assert "uncited=" in sections["aml"]["draft_grounding"]
    assert sections["aml"]["grounding"] == "ok"  # applies only to the template
    assert sections["negative_tests"][0]["status"] == "not_run"
    assert sections["cost"]["this_run"]["requests"] == 2
    guard = ns["guard"]
    assert guard.usage.usd >= cap.estimate_usd(_spec(), 6000, 1024)  # the failed call's reservation stays
    assert (tmp_path / "board-import.json").is_file() and client.closed


@pytest.mark.parametrize("stop,cited", [("end_turn", True), ("end_turn", False), ("max_tokens", True)])
def test_notebook_drafts_require_completion_before_citations_and_grounding(
    monkeypatch, tmp_path, stop, cited,
) -> None:
    evidence, template = cap.aml_review_request("AML-2026-5001")
    # Even text with every ID must not pass if the reply stopped at its limit.
    narrative = "Deposits " + " ".join(f"[{txn}]" for txn in evidence.transaction_ids)
    client = _Failing({3})  # separate temperature probe fails without a retry
    client.reply.stop_reason = stop
    policy = SimpleNamespace(source="synthetic-policy/credit_policy.md#CP-8")

    def send(**kwargs):
        block = client.reply.content[0]
        block.text = (
            "Hold for review. A credit officer decides.\n\n*Note for you (not for the file):* Check the hold."
            if not client.calls else narrative
        )
        block.citations = [policy] if cited and not client.calls else []
        return client._create(**kwargs)

    client.messages.create = send
    ns = _run_notebook(monkeypatch, tmp_path, model_access=True, client=client)
    assert [c["max_tokens"] for c in client.calls] == [3072, 3072, 128]
    prompt = client.calls[0]["messages"][0]["content"][-1]["text"]
    assert "at least one native search result citation" in prompt and "Do not mention any alert" in prompt
    sections = ns["pack"]["sections"]
    credit, aml = sections["credit"], sections["aml"]
    assert credit["hold_note"]["stop_reason"] == aml["draft_stop_reason"] == stop
    assert credit["hold_note"]["made"] is credit["citations_valid"] is (cited and stop == "end_turn")
    if credit["hold_note"]["made"]:
        assert credit["hold_note"]["text"] == "Hold for review. A credit officer decides."
        assert "Check the hold" not in (tmp_path / "examiner-pack.json").read_text(encoding="utf-8")
    assert sections["cost"]["this_run"]["output_tokens"] == 40
    if stop == "end_turn":
        assert aml["draft_made"] and aml["narrative_source"] == "claude"
        assert aml["draft_grounding"] == "ok" and aml["narrative"] == narrative
    else:
        assert not aml["draft_made"] and aml["draft_grounding"] is None
        assert aml["narrative_source"].startswith("template_draft_not_made: INCOMPLETE")
        assert aml["narrative"] == template.narrative and credit["hold_note"]["text"] == ""
        assert ns["entries"]["OPS-009"]["notes"].startswith("Partial: not made: hold note, SAR draft.")

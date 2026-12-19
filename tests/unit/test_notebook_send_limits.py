"""Offline replays of the workshop cells, including transport and local refusals."""

import json
import re
import sys
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import anthropic
import httpx2
import pytest
from scripts.build_notebooks import parse_spec

from fsi_workshop import budget, clients, config
from fsi_workshop.lab_notebook_helpers import text_from
from fsi_workshop.telemetry import timed
from fsi_workshop.thinking import output_cap, thinking_off
from fsi_workshop.validation_budget import ValidationLedger, ValidationMiddleware

ROOT = Path(__file__).resolve().parents[2]


def code_cells(number):
    path, = (ROOT / "notebooks_src").glob(f"*/{number}-*.py")
    return [compile("".join(cell["source"]), str(path), "exec")
            for cell in parse_spec(path) if cell["cell_type"] == "code"]


@pytest.mark.parametrize(("tpm", "counted"), [(50_000, 8_500), (200_000, 73_572)])
def test_long_case_cells_pace_cold_prefixes_and_require_real_compaction(
    monkeypatch, capsys, tpm, counted,
):
    from fsi_workshop import long_running

    now = [0.0]
    pacer = long_running.TurnPacer(
        clock=lambda: now[0], sleep=lambda delay: now.__setitem__(0, now[0] + delay),
    )
    monkeypatch.setattr(long_running, "TurnPacer", lambda: pacer)
    spec = config.ModelSpec(deployment="small", model_id="claude-haiku-5-5",
                            tpm=tpm, otpm=8_000, input_cost_per_mtok=0.10,
                            cache_write_cost_per_mtok=0.125, output_cost_per_mtok=0.50)
    client = Mock()
    client.with_options.return_value = client
    client.messages.count_tokens.return_value.input_tokens = counted
    monkeypatch.setattr(clients, "workshop_client", lambda role: (client, spec, None))
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.chdir(ROOT)
    calls = []

    def send(**kwargs):
        prefix, question = kwargs["messages"][0]["content"]
        assert prefix["cache_control"] == {"type": "ephemeral"}
        assert question["text"].startswith("List each loan packet")
        assert ("accounts_transactions" in prefix["text"]) == (counted > 50_000)
        compact = counted > 50_000 and "context_management" in kwargs
        calls.append((now[0], counted * (2 if compact else 1), kwargs["max_tokens"], prefix["text"]))
        recent = [row for row in calls if now[0] - row[0] < 60]
        assert sum(row[1] for row in recent) <= tpm
        assert sum(row[2] for row in recent) <= spec.otpm
        content = [SimpleNamespace(type="text", text="Draft")]
        usage = {"cache_creation_input_tokens": counted, "output_tokens": 20}
        if compact:
            content.insert(0, SimpleNamespace(type="compaction", content="Summary"))
            usage = {"iterations": [dict(usage, type="compaction"), dict(usage, type="message")]}
        return SimpleNamespace(usage=usage, content=content, stop_reason="end_turn")

    client.beta.messages.create.side_effect = send
    client.beta.messages.stream.side_effect = lambda **kwargs: nullcontext(
        SimpleNamespace(get_final_message=lambda: send(**kwargs)))
    scope = {}
    for cell in code_cells(37)[:7]:  # through the effort and operator turns, including both streams
        exec(cell, scope)  # noqa: S102 - synthetic offline client above
    assert len(calls) == scope["guard"].usage.requests == 11
    assert len({row[3] for row in calls}) == 1 and now[0] >= 60
    assert scope["comp_passes"] == (3 if counted > 50_000 else 0)
    assert ("No server compaction observed" in capsys.readouterr().out) == (counted < 50_000)


def pdf_probe(create):
    scope = dict(anthropic=anthropic, re=re, timed=timed, text_from=text_from,
                 model=config.ModelSpec(deployment="pdf", model_id="claude-haiku-5-5"),
                 output_cap=output_cap, thinking_off=thinking_off, pdf_b64="synthetic",
                 client=SimpleNamespace(messages=SimpleNamespace(create=create)))
    exec(code_cells(15)[1], scope)  # noqa: S102 - repository notebook cell with offline client


@pytest.mark.parametrize(("stop", "answer", "failure"), [
    ("end_turn", "C-104 reserve $12,500", None),
    ("max_tokens", "C-104 reserve $12,500", RuntimeError),
    ("end_turn", "C-104", AssertionError),
])
def test_pdf_acceptance_requires_both_fields_and_completion(capsys, stop, answer, failure):
    create = Mock(return_value=SimpleNamespace(
        stop_reason=stop, content=[SimpleNamespace(type="text", text=answer)],
        usage=SimpleNamespace(input_tokens=100, output_tokens=10)))
    if failure:
        with pytest.raises(failure):
            pdf_probe(create)
        assert "accepted:" not in capsys.readouterr().out
    else:
        pdf_probe(create)
        assert "accepted: YES stop_reason=end_turn" in capsys.readouterr().out
    create.assert_called_once()


@pytest.mark.parametrize(("status", "message", "rejection"), [
    (400, "Unsupported application/pdf", True),
    (422, "Invalid document block", True),
    (400, "messages.0.content.0.document.source: unsupported", True),
    (400, "See the reference document for the required model parameter", False),
    (400, "max_tokens is required", False),
    (422, "Invalid model", False),
    (401, "PDF access denied", False),
    (403, "PDF access denied", False),
    (429, "PDF quota exhausted", False),
    (503, "PDF service unavailable", False),
])
def test_pdf_service_errors(capsys, status, message, rejection):
    response = httpx2.Response(status, request=httpx2.Request("POST", "https://unit.invalid"))
    error = anthropic.APIStatusError(message, response=response, body={"error": {"message": message}})
    if rejection:
        pdf_probe(Mock(side_effect=error))
        assert "PDF document block accepted: NO" in capsys.readouterr().out
    else:
        with pytest.raises(anthropic.APIStatusError) as caught:
            pdf_probe(Mock(side_effect=error))
        assert caught.value is error
        out = capsys.readouterr().out
        assert "inconclusive" in out and "accepted:" not in out


@pytest.mark.parametrize("throttle", [None, 1, 2, 4, 7])
def test_effort_run_keeps_all_eight_slots(monkeypatch, tmp_path, capsys, throttle):
    cfg = config.load_models_config(ROOT / "config/models.example.yaml")
    ledger = ValidationLedger({
        "attempt_id": "effort", "max_usd": 0.08, "max_requests": 8,
        "max_input_tokens": 12000, "receipt_path": str(tmp_path / "attempt.jsonl"),
    }, list(cfg.models.values()))
    scope, sent = {}, []
    clock = [0.0]
    pacer = budget.OtpmPacer(clock=lambda: clock[0],
                             sleep=lambda delay: clock.__setitem__(0, clock[0] + delay))
    reservations = Mock(wraps=pacer.note)
    monkeypatch.setattr(pacer, "note", reservations)
    monkeypatch.setattr(budget, "OtpmPacer", Mock(return_value=pacer, cap=pacer.cap))
    monkeypatch.setattr(config, "get_config", lambda: (None, cfg))
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.chdir(ROOT)

    def serve(request):
        sent.append(json.loads(request.content))
        assert scope["guard"].usage.requests == len(sent) == ledger.requests == reservations.call_count
        if len(sent) == throttle:
            return httpx2.Response(429, json={"type": "error", "error": {
                "type": "rate_limit_error", "message": "quota"}})
        return httpx2.Response(200, json={
            "id": "msg_offline", "type": "message", "role": "assistant",
            "model": sent[-1]["model"], "content": [{"type": "text", "text": "OK"}],
            "stop_reason": "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 20, "output_tokens": 10},
        })

    with anthropic.AnthropicFoundry(
        base_url="https://unit.invalid/anthropic", azure_ad_token_provider=lambda: "offline",
        max_retries=0, middleware=[ValidationMiddleware(ledger)],
        http_client=httpx2.Client(transport=httpx2.MockTransport(serve)),
    ) as client:
        factory = Mock(return_value=client)
        monkeypatch.setattr(clients, "build_client", factory)
        for cell in code_cells(18):
            exec(cell, scope)  # noqa: S102 - repository cells, transport replaced above
        factory.assert_called_once_with(cfg.foundry, max_retries=0)
    assert [x["max_tokens"] for x in sent] == [1088, 16, 16, 2000, 8000, 8000, 1500, 1500]
    assert [x["model"] for x in sent[-2:]] == [cfg.role(r).deployment for r in ("sonnet", "opus")]
    assert scope["guard"].usage.requests == ledger.requests == reservations.call_count == 8
    assert scope["guard"].usage.output_tokens == (80 if throttle is None else 70)
    assert len(scope["rows"]) == 5 and scope["rows"][-1]["complete"]
    if throttle in (1, 2):
        assert scope["rejected_probes"] == [{
            "probe": "enabled" if throttle == 1 else "disabled", "http_status": 429,
        }]
    if throttle in (4, 7):
        rejected = scope["rows"][throttle - 4]
        assert rejected["http_status"] == 429 and rejected not in scope["complete"]
    summary = capsys.readouterr().out.split("per model at effort=low:")[-1]
    assert cfg.role("opus").model_id in summary
    assert (cfg.role("sonnet").model_id in summary) == (throttle != 7)
    with pytest.raises(budget.BudgetExceeded, match="request ceiling"):
        scope["send_once"](cfg.role("small"), 16)
    assert len(sent) == 8 and reservations.call_count == 8


def search_cell(client, model, guard):
    scope = dict(LIVE=True, client=client, BudgetGuard=Mock(return_value=guard), model=model,
                 alerts=[{"alert_id": "TEST-22"}], output_cap=output_cap, thinking_off=thinking_off)
    cells = code_cells(22)
    for cell in (cells[2], cells[-1]):
        exec(cell, scope)  # noqa: S102 - repository cells with offline transport
    scope["BudgetGuard"].assert_called_once_with(
        max_usd=0.03, max_requests=1, max_turns=1, label="nb22-tool-search")


@pytest.mark.parametrize(("passes", "validate", "selected"), [
    (10, True, True), (2, False, False), (None, True, True), (11, True, True), (11, False, True),
])
def test_search_cell_sends_once_and_checks_receipt(tmp_path, capsys, passes, validate, selected):
    model = config.load_models_config(ROOT / "config/models.example.yaml").role("small")
    guard = budget.BudgetGuard(max_usd=0.03, max_requests=1, max_turns=1)
    guard.check_before_request = Mock(wraps=guard.check_before_request)
    ledger = ValidationLedger({
        "attempt_id": "tool-search", "max_usd": 0.11, "max_requests": 6,
        "max_input_tokens": 12000, "receipt_path": str(tmp_path / "attempt.jsonl"),
    }, [model])
    sent = []

    def serve(request):
        payload = json.loads(request.content)
        sent.append(payload)
        assert payload["tools"][0]["type"] == "tool_search_tool_regex_20251119"
        assert all(t["defer_loading"] for t in payload["tools"][1:])
        assert payload["max_tokens"] == 400
        estimate = len(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()) + 1024
        guard.check_before_request.assert_called_once_with(model, 10 * estimate, 400)
        if validate:
            row = json.loads(ledger.path.read_text().splitlines()[-1])
            assert row["event"] == "reserved" and row["input_passes"] == 10
            assert row["input_bound"] == estimate
        usage = {"input_tokens": 30, "output_tokens": 5}
        if passes:
            usage["iterations"] = [{"type": "message", **usage} for _ in range(passes)]
        blocks = [
            {"type": "server_tool_use", "id": "srv", "name": "tool_search_tool_regex",
             "input": {"pattern": "alert"}},
            {"type": "tool_search_tool_result", "tool_use_id": "srv", "content": {
                "type": "tool_search_tool_search_result",
                "tool_references": [{"type": "tool_reference", "tool_name": "get_alert"}]}},
        ]
        if selected:
            blocks.append({"type": "tool_use", "name": "get_alert", "id": "lookup",
                           "input": {"alert_id": "TEST-22"}})
        return httpx2.Response(200, json={
            "id": "msg_search", "type": "message", "role": "assistant", "model": model.deployment,
            "content": blocks, "usage": usage, "stop_sequence": None,
            "stop_reason": "tool_use" if selected else "end_turn",
        })

    with anthropic.AnthropicFoundry(
        base_url="https://unit.invalid/anthropic", azure_ad_token_provider=lambda: "offline",
        middleware=[ValidationMiddleware(ledger)] if validate else [],
        http_client=httpx2.Client(transport=httpx2.MockTransport(serve)),
    ) as client:
        if passes == 11:
            with pytest.raises(budget.BudgetExceeded, match="more sampling passes than reserved"):
                search_cell(client, model, guard)
        else:
            search_cell(client, model, guard)
    assert len(sent) == 1
    out = capsys.readouterr().out
    if passes == 11:
        assert "STOP:" in out and "PASS:" not in out
        if validate:
            assert json.loads(ledger.path.read_text().splitlines()[-1])["observed_passes"] == 11
        else:
            assert "recorded 11 sampling passes" in out
    else:
        assert guard.usage.requests == 1 and guard.usage.input_tokens == 30 * (passes or 1)
        assert guard.usage.output_tokens == 5 * (passes or 1)
        verdict = "PASS: deferred tool selected after search" if selected else "CHECK: no deferred"
        assert out.index("[0] server_tool_use") < out.index("[1] tool_search_tool_result") < out.index(verdict)
        if validate:
            assert ledger.requests == 1 and not ledger.holds
            assert ledger.accounted_usd == pytest.approx(guard.usage.usd)


def test_search_cell_stops_before_send_if_ten_inputs_exceed_three_cents():
    model = config.ModelSpec(deployment="test", model_id="claude-haiku-5-5", input_cost_per_mtok=1)
    guard = budget.BudgetGuard(max_usd=0.03, max_requests=1)
    client = Mock()
    with pytest.raises(budget.BudgetExceeded, match="cost ceiling"):
        search_cell(client, model, guard)
    assert not client.mock_calls and guard.usage.requests == 0


@pytest.mark.parametrize("number", [49, 50])
@pytest.mark.parametrize("reply", [
    {"stop_reason": "max_tokens", "draft": ""},
    {"stop_reason": "max_tokens", "draft": "partial"},
    {"stop_reason": "end_turn", "draft": "   "},
    {"draft": "old runtime with no stop reason"},
])
def test_hosted_notebooks_reject_incomplete_drafts_before_use(number, reply):
    path, = (ROOT / "notebooks_src").glob(f"*/{number}-*.py")
    cells = ["".join(cell["source"]) for cell in parse_spec(path) if cell["cell_type"] == "code"]
    variable = "draft" if number == 49 else "response"
    code, = (cell for cell in cells if f'if {variable}.get("stop_reason")' in cell)
    start = code.index(f'if {variable}.get("stop_reason")')
    end = code.index("\nassert ", start)
    with pytest.raises(RuntimeError, match="Incomplete hosted draft"):
        exec(code[start:end], {variable: reply})  # noqa: S102 - notebook acceptance check only


@pytest.mark.parametrize(("reason", "answer"), [
    ("max_tokens", "Partial"), ("end_turn", " "), ("end_turn", "Draft"),
])
def test_committee_cell_checks_completion_before_display(monkeypatch, capsys, reason, answer):
    from fsi_workshop import agent_governance

    client = Mock()
    client.with_options.return_value = client
    client.messages.create.return_value = SimpleNamespace(
        stop_reason=reason, content=[SimpleNamespace(type="text", text=answer)],
        usage=SimpleNamespace(input_tokens=12, output_tokens=34),
    )
    spec = config.ModelSpec(deployment="small", model_id="claude-haiku-5-5", otpm=8_000)
    monkeypatch.setattr(clients, "workshop_client", lambda role: (client, spec, None))
    scope = dict(ag=agent_governance, identity=[], estate={}, policy_summary=[],
                 inventory_summary=[], agent={"approver_id": "AGT-016"})
    cell = code_cells(58)[5]
    if reason != "end_turn" or not answer.strip():
        with pytest.raises(RuntimeError, match="Incomplete committee note"):
            exec(cell, scope)  # noqa: S102 - repository notebook cell with offline client
        assert not capsys.readouterr().out
    else:
        exec(cell, scope)  # noqa: S102 - repository notebook cell with offline client
        assert "Draft" in capsys.readouterr().out
    assert scope["guard"].usage.output_tokens == 34
    client.with_options.assert_called_once_with(max_retries=0)
    assert client.messages.create.call_args.kwargs["max_tokens"] == 1_024
    assert client.messages.create.call_args.kwargs["thinking"] == {"type": "disabled"}

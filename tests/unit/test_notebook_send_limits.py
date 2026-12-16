"""Offline replays of the workshop cells, including transport and local refusals."""

import json
import re
import sys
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


def test_search_cell_declines_unbounded_request(capsys):
    client = Mock()
    scope = dict(LIVE=True, client=client, BudgetGuard=budget.BudgetGuard)
    cells = code_cells(22)
    for cell in (cells[2], cells[-1]):
        exec(cell, scope)  # noqa: S102 - offline tool definitions and preflight only
    assert scope["ts_guard"].usage.requests == 0 and not client.mock_calls
    assert "NOT RUN: tool search has no enforceable sampling-pass limit" in capsys.readouterr().out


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

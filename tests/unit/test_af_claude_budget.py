"""Budget middleware for the Agent Framework labs (notebooks 45-48): request-size
estimate covers the whole request, and cached usage is not double-charged."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

pytest.importorskip("agent_framework")

from agent_framework import Content, Message, MiddlewareFailure, tool  # noqa: E402

from fsi_workshop import af_claude  # noqa: E402
from fsi_workshop.budget import BudgetGuard  # noqa: E402
from fsi_workshop.config import ModelSpec  # noqa: E402

SPEC = ModelSpec(deployment="claude-haiku-5-5", input_cost_per_mtok=1.0, output_cost_per_mtok=5.0,
                 cache_read_cost_per_mtok=0.10, cache_write_cost_per_mtok=1.25)


def _run(mw, context):
    called = []

    async def call_next():
        called.append(True)
        context.result = SimpleNamespace(usage_details={"input_token_count": 10, "output_token_count": 1})

    asyncio.run(mw(context, call_next))
    return called


def test_large_tool_result_is_refused_before_the_request() -> None:
    big = "x" * 50_000
    messages = [Message("user", ["hi"]),
                Message("tool", [Content.from_function_result(call_id="c1", result=big)])]
    assert len(messages[-1].text or "") < 1000  # Message.text leaves tool results out
    ledger = af_claude.RunLedger(guard=BudgetGuard(max_usd=0.001, label="t"), spec=SPEC)
    mw = af_claude.budget_chat_middleware(ledger)
    ctx = SimpleNamespace(messages=messages, options={"max_tokens": 1}, result=None)
    with pytest.raises(MiddlewareFailure):
        _run(mw, ctx)
    assert ledger.model_calls == []


def test_instructions_and_tool_schemas_count_toward_the_estimate() -> None:
    base = af_claude.estimate_request_tokens([Message("user", ["hi"])], {})
    with_opts = af_claude.estimate_request_tokens(
        [Message("user", ["hi"])],
        {"instructions": "y" * 30_000, "tools": [tool(af_claude.compute_dscr, approval_mode="never_require")]})
    assert with_opts - base >= 10_000
    big_instr = af_claude.RunLedger(guard=BudgetGuard(max_usd=0.001, label="t"), spec=SPEC)
    ctx = SimpleNamespace(messages=[Message("user", ["hi"])],
                          options={"max_tokens": 1, "instructions": "y" * 50_000}, result=None)
    with pytest.raises(MiddlewareFailure):
        _run(af_claude.budget_chat_middleware(big_instr), ctx)


def test_small_request_passes_and_is_recorded() -> None:
    ledger = af_claude.RunLedger(guard=BudgetGuard(max_usd=0.05, label="t"), spec=SPEC)
    ctx = SimpleNamespace(messages=[Message("user", ["hi"])], options={"max_tokens": 50}, result=None)
    assert _run(af_claude.budget_chat_middleware(ledger), ctx) == [True]
    assert ledger.model_calls[0]["input_tokens"] == 10


def test_cached_usage_is_not_double_charged() -> None:
    usage = af_claude.usage_for_guard({"input_token_count": 10_100, "cache_read_input_token_count": 10_000,
                                       "output_token_count": 10})
    assert usage == {"input_tokens": 100, "output_tokens": 10,
                     "cache_read_input_tokens": 10_000, "cache_creation_input_tokens": 0}
    write = af_claude.usage_for_guard({"input_token_count": 2_100, "cache_creation_input_token_count": 2_000,
                                       "output_token_count": 0})
    assert write["input_tokens"] == 100 and write["cache_creation_input_tokens"] == 2_000
    guard = BudgetGuard(max_usd=1.0, label="t")
    guard.record(SPEC, usage)
    assert guard.usage.usd == pytest.approx(0.00115, abs=1e-6)


def test_unsupported_parameter_probe_transmits_the_parameter_and_reports_400() -> None:
    import anthropic
    import httpx

    sent = {}

    class Messages:
        async def create(self, **kwargs):
            sent.update(kwargs)
            response = httpx.Response(400, request=httpx.Request("POST", "https://example.invalid/v1/messages"))
            raise anthropic.BadRequestError("temperature: Extra inputs are not permitted", response=response,
                                            body=None)

    fake = SimpleNamespace(anthropic_client=SimpleNamespace(messages=Messages()))
    spec = SPEC.model_copy(update={"rejects_sampling": ["temperature"]})
    guard = BudgetGuard(max_usd=0.01, label="t")
    out = asyncio.run(af_claude.unsupported_parameter_probe(fake, spec, guard))
    assert sent["extra_body"] == {"temperature": 0.2} and sent["max_tokens"] == 16
    assert out["status"] == 400 and "temperature" in out["error"] and out["listed_as_rejected"]
    assert guard.usage.requests == 0

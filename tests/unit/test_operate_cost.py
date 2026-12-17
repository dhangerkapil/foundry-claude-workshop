import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx2
import pytest
from anthropic import AnthropicFoundry, BadRequestError
from scripts.build_notebooks import parse_spec

from fsi_workshop.budget import BudgetExceeded, BudgetGuard, estimate_usd
from fsi_workshop.config import ModelSpec
from fsi_workshop.operate_cost import (
    answer_status,
    bounded_message,
    cost_per_case,
    eligible_router_deployments,
    estate_cost_rows,
    load_estate,
)


def spec(name="claude-haiku-5-5"):
    return ModelSpec(deployment=name, model_id=name, input_cost_per_mtok=1, output_cost_per_mtok=5)


def client(model="claude-haiku-5-5", error=None, stop_reason="end_turn", text="review", output_tokens=5):
    def create(**kwargs):
        calls.append(kwargs)
        if error:
            raise error
        return SimpleNamespace(model=model, usage=SimpleNamespace(input_tokens=15, output_tokens=output_tokens),
                               content=[SimpleNamespace(type="text", text=text)], stop_reason=stop_reason)
    calls = []
    return SimpleNamespace(max_retries=0, messages=SimpleNamespace(create=create)), calls


@pytest.mark.parametrize("stop_reason,expected", [
    ("end_turn", "complete"),
    ("max_tokens", "truncated"),
    ("tool_use", "stopped: tool_use"),
    (None, "stopped: None"),
])
def test_answer_status_preserves_unknown_or_incomplete_stops(stop_reason, expected):
    assert answer_status(stop_reason) == expected


@pytest.mark.parametrize("stop_reason,text", [
    ("end_turn", "Two sentences. Review separately."),
    ("max_tokens", "Partial answer"), ("tool_use", "Partial answer"),
    (None, "Partial answer"), ("end_turn", "  \n"),
])
def test_notebook60_direct_cell_requires_complete_visible_text(stop_reason, text):
    path = Path(__file__).resolve().parents[2] / "17-operate-and-cost/60-claude-router-cost-per-case.ipynb"
    notebook = json.loads(path.read_text(encoding="utf-8"))
    cell = next("".join(c["source"]) for c in notebook["cells"]
                if c["cell_type"] == "code" and "direct = bounded_message(" in "".join(c["source"]))
    sdk, calls = client(stop_reason=stop_reason, text=text, output_tokens=160)
    guard = BudgetGuard(max_requests=4, max_usd=.1)
    namespace = {"json": json, "client": sdk, "small": spec(), "guard": guard,
                 "bounded_message": bounded_message, "cost_rows": estate_cost_rows(load_estate())}
    code = compile(cell, str(path), "exec")
    if stop_reason == "end_turn" and text.strip():
        exec(code, namespace)  # noqa: S102 - repository-owned cell with an offline client
        assert namespace["direct"]["text"] == text
    else:
        with pytest.raises(RuntimeError, match="INCOMPLETE direct answer"):
            exec(code, namespace)  # noqa: S102
    assert len(calls) == guard.usage.requests == 1
    assert calls[0]["max_tokens"] == 512 and calls[0]["thinking"] == {"type": "disabled"}
    assert guard.usage.usd == pytest.approx(estimate_usd(spec(), 4096, 512))


def test_direct_cap_reserves_thinking_headroom_within_otpm_and_checks_returned_usage():
    model = spec("claude-sonnet-5-5").model_copy(update={"otpm": 900})
    sdk, calls = client(model=model.model_id, output_tokens=901)
    guard = BudgetGuard(max_usd=estimate_usd(model, 4096, 899))
    with pytest.raises(BudgetExceeded):
        bounded_message(sdk, model, "summarize", guard, answer_tokens=512)
    assert not calls and guard.usage.requests == 0
    guard.max_usd = estimate_usd(model, 4096, 900)
    with pytest.raises(RuntimeError, match="usage exceeded"):
        bounded_message(sdk, model, "summarize", guard, answer_tokens=512)
    assert calls[0]["max_tokens"] == 900 and calls[0]["thinking"] == {"type": "between_tools"}
    assert guard.usage.usd == pytest.approx(guard.max_usd)


@pytest.mark.parametrize("stop_reason", ["end_turn", "max_tokens", "tool_use", None])
def test_notebook61_receipt_retains_stop_reason_and_answer_status(tmp_path, stop_reason):
    """Execute only the notebook's receipt cell with an offline Messages result."""
    sdk, _ = client(stop_reason=stop_reason)
    guard = BudgetGuard(max_requests=1, max_usd=.1)
    live = bounded_message(sdk, spec(), "summarize", guard)
    source = Path(__file__).resolve().parents[2] / (
        "notebooks_src/17-operate-and-cost/61-quota-resilience-fallback.py"
    )
    receipt_cell = next(
        "".join(cell["source"]) for cell in parse_spec(source)
        if cell["cell_type"] == "code" and cell["source"][0].startswith("receipt =")
    )
    namespace = {
        "json": json, "datetime": datetime, "UTC": UTC, "REPO_ROOT": tmp_path,
        "contact": {"agent_id": "AGT-008"}, "plan": {}, "retry_trace": [],
        "live": live, "live_answer_status": answer_status(live["stop_reason"]),
        "negative_probe": {"status": "not_run_offline"}, "guard": guard,
        "client": SimpleNamespace(close=lambda: None),
    }
    # The repository-owned cell is the behavior under test; no user input executes.
    exec(compile(receipt_cell, str(source), "exec"), namespace)  # noqa: S102
    receipt = json.loads((tmp_path / ".artifacts/61-resilience/receipt.json").read_text(
        encoding="utf-8"
    ))
    assert live["stop_reason"] == stop_reason
    assert receipt["live_fallback"]["stop_reason"] == stop_reason
    assert receipt["live_fallback"]["answer_status"] == answer_status(stop_reason)


def test_cost_denominator_and_fixed_cost():
    assert cost_per_case(input_tokens=1_000_000, output_tokens=100_000,
                         input_rate=2, output_rate=10, cases=10, fixed_cost_usd=1) == .4
    with pytest.raises(ValueError, match="zero cases"):
        cost_per_case(input_tokens=0, output_tokens=0, input_rate=1, output_rate=1, cases=0)
    with pytest.raises(ValueError):
        cost_per_case(input_tokens=-1, output_tokens=0, input_rate=1, output_rate=1, cases=1)


def test_real_d08_token_math_matches_fixture_with_rounding():
    raw = load_estate()
    rows = estate_cost_rows(raw)
    assert len(rows) == len(raw) and len(rows) >= 10
    for observed, synthetic in zip(rows, raw, strict=True):
        unrounded = [
            (m["input_tokens"] * m["input_usd_per_mtok"]
             + m["output_tokens"] * m["output_usd_per_mtok"]) / 1_000_000
            for m in synthetic["models"]
        ]
        # D08 rounds model charges to cents before dividing by cases. Our
        # analysis keeps precision until the final six-decimal presentation.
        assert round(sum(round(cost, 2) for cost in unrounded), 2) == synthetic["usage"]["cost_usd"]
        assert synthetic["usage"]["cost_per_case_usd"] == round(
            synthetic["usage"]["cost_usd"] / synthetic["usage"]["cases"], 4)
        assert observed["cost_per_case_usd"] == round(
            sum(unrounded) / synthetic["usage"]["cases"], 6)


def test_router_eligibility_requires_pool_version_sku_and_success():
    good = {"name": "eligible", "sku": {"name": "GlobalStandard"}, "properties": {
        "model": {"name": "claude-haiku-5-5", "version": "1", "format": "Anthropic"},
        "provisioningState": "Succeeded"}}
    import copy
    rows = [good]
    # Negative fixture: an older deployment must be excluded from the 5.5 pool.
    for key, value in (("version", "2"), ("name", "claude-sonnet-4-6")):
        bad = copy.deepcopy(good)
        bad["properties"]["model"][key] = value
        rows.append(bad)
    zoned = copy.deepcopy(good)
    zoned["sku"]["name"] = "DataZoneStandard"
    rows.append(zoned)
    assert eligible_router_deployments(rows) == ["eligible"]


def test_auto_sends_messages_auto_and_prices_selected_model():
    sdk, calls = client()
    guard = BudgetGuard(max_requests=1, max_usd=.1)
    result = bounded_message(sdk, spec(), "summarize", guard, model_name="auto",
                             verified_router_models=frozenset({spec().model_id}),
                             route_prices={spec().model_id: spec()})
    assert calls[0]["model"] == "auto" and calls[0]["max_tokens"] == 128
    assert result["estimated_usd"] == .00004
    assert guard.usage.usd > result["estimated_usd"]
    with pytest.raises(BudgetExceeded):
        bounded_message(sdk, spec(), "summarize", guard)
    assert len(calls) == 1


def test_failed_attempt_retains_reservation_and_cannot_retry_unbounded():
    sdk, calls = client(error=TimeoutError("ambiguous"))
    guard = BudgetGuard(max_requests=1, max_usd=.1)
    with pytest.raises(TimeoutError):
        bounded_message(sdk, spec(), "summarize", guard)
    assert guard.usage.requests == 1 and guard.usage.usd > 0
    with pytest.raises(BudgetExceeded):
        bounded_message(sdk, spec(), "summarize", guard)
    assert len(calls) == 1


def test_negative_probe_reaches_real_sdk_transport_and_preserves_budget(monkeypatch):
    """Exercise the locked SDK signature; no network or real credential is used."""
    monkeypatch.delenv("ANTHROPIC_FOUNDRY_API_KEY", raising=False)
    requests = []

    def reject_temperature(request):
        requests.append(json.loads(request.content))
        return httpx2.Response(400, json={
            "type": "error", "error": {
                "type": "invalid_request_error", "message": "temperature is not supported",
            },
        })

    guard = BudgetGuard(max_requests=1, max_usd=.1)
    with AnthropicFoundry(
        base_url="https://example.invalid/anthropic/",
        azure_ad_token_provider=lambda: "offline-test-token",
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(reject_temperature)),
    ) as sdk:
        with pytest.raises(BadRequestError) as error:
            bounded_message(sdk, spec(), "Reply OK.", guard, temperature=0)
        assert error.value.status_code == 400
        assert "temperature" in str(error.value.body)
        assert requests == [{"model": spec().deployment, "max_tokens": 128,
                             "messages": [{"role": "user", "content": "Reply OK."}],
                             "thinking": {"type": "disabled"},
                             "temperature": 0}]
        assert guard.usage.requests == 1 and guard.usage.usd > 0
        with pytest.raises(BudgetExceeded):
            bounded_message(sdk, spec(), "Reply OK.", guard, temperature=0)
        assert len(requests) == 1


def test_negative_probe_allowlist_rejects_before_reservation_or_network():
    sdk, calls = client()
    guard = BudgetGuard(max_requests=1, max_usd=.1)
    with pytest.raises(ValueError, match="only the documented temperature"):
        bounded_message(sdk, spec(), "Reply OK.", guard, top_p=.1)
    assert calls == []
    assert guard.usage.requests == 0 and guard.usage.usd == 0


def test_unknown_router_model_is_not_free():
    sdk, _ = client(model="unpriced")
    with pytest.raises(ValueError, match="unpriced"):
        bounded_message(sdk, spec(), "summarize", BudgetGuard(), model_name="auto",
                        verified_router_models=frozenset({spec().model_id}),
                        route_prices={spec().model_id: spec()})


def test_reject_hidden_retries_and_oversized_prompt_before_network():
    sdk, calls = client()
    sdk.max_retries = 2
    with pytest.raises(ValueError, match="retries"):
        bounded_message(sdk, spec(), "test", BudgetGuard())
    sdk.max_retries = 0
    with pytest.raises(ValueError, match="UTF-8"):
        bounded_message(sdk, spec(), "x" * 4001, BudgetGuard())
    with pytest.raises(ValueError, match="cover every"):
        bounded_message(sdk, spec(), "test", BudgetGuard(), model_name="auto",
                        verified_router_models=frozenset({"costly"}),
                        route_prices={"costly": spec().model_copy(update={"output_cost_per_mtok": 50})})
    assert calls == []


@pytest.mark.parametrize("field,value", [("input_cost_per_mtok", float("nan")),
                                       ("output_cost_per_mtok", float("inf")),
                                       ("data_zone_uplift", -1),
                                       ("data_zone_uplift", float("nan"))])
def test_invalid_prices_fail_before_network(field, value):
    sdk, calls = client()
    with pytest.raises(ValueError, match="prices"):
        bounded_message(sdk, spec().model_copy(update={field: value}), "test", BudgetGuard())
    assert calls == []


def test_auto_without_complete_verified_pool_never_sends():
    sdk, calls = client()
    with pytest.raises(ValueError, match="complete verified"):
        bounded_message(sdk, spec(), "test", BudgetGuard(), model_name="auto",
                        route_prices={spec().model_id: spec()})
    assert calls == []

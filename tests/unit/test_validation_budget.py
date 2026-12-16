"""The opt-in release ledger must deny before send and retain uncertain spend."""

import json
from types import SimpleNamespace

import pytest

from fsi_workshop.budget import BudgetExceeded
from fsi_workshop.config import ModelSpec
from fsi_workshop.validation_budget import (
    ValidationLedger,
    ValidationMiddleware,
    validation_client_options,
    validation_raw_call,
)


def model():
    return ModelSpec(deployment="test-haiku", model_id="claude-haiku-5-5",
                     input_cost_per_mtok=0.1, output_cost_per_mtok=0.5,
                     cache_write_cost_per_mtok=0.125)


def ledger(tmp_path, **overrides):
    manifest = {"attempt_id": "unit-attempt", "max_usd": 0.05,
                "max_requests": 4, "max_input_tokens": 12000,
                "receipt_path": str(tmp_path / "receipt.jsonl"), **overrides}
    return ValidationLedger(manifest, [model()])


def body(**overrides):
    return {"model": "test-haiku", "max_tokens": 100,
            "messages": [{"role": "user", "content": "Synthetic sample"}], **overrides}


def request(payload=None, **overrides):
    return SimpleNamespace(json=payload or body(), method="POST", path="/v1/messages",
                           stream=False, retries_taken=0,
                           options=SimpleNamespace(extra_json=None), **overrides)


def response(**overrides):
    data = {"id": "msg_test", "model": "claude-haiku-5-5", "stop_reason": "end_turn",
            "usage": {"input_tokens": 20, "output_tokens": 10}}
    return SimpleNamespace(status_code=200, headers={"request-id": "req_test"},
                           parse=lambda: data, json=lambda: data, **overrides)


def test_shared_sdk_and_raw_cannot_exceed_aggregate_sends(tmp_path, monkeypatch):
    shared = ledger(tmp_path, max_requests=2)
    monkeypatch.setattr("fsi_workshop.validation_budget.validation_ledger", lambda: shared)
    sends = []
    first, second = {}, {}
    assert validation_client_options(5, first) == 0
    assert validation_client_options(3, second) == 0
    first["middleware"][0].handle(request(), lambda _: sends.append(1) or response())
    validation_raw_call(body(), lambda: sends.append(2) or response())
    with pytest.raises(BudgetExceeded, match="aggregate"):
        second["middleware"][0].handle(request(), lambda _: sends.append(3) or response())
    assert sends == [1, 2]
    rows = [json.loads(row) for row in shared.path.read_text().splitlines()]
    assert sum(row["event"] == "completed" for row in rows) == 2
    assert "Synthetic sample" not in shared.path.read_text()
    assert all(row["request_id"] == "req_test" for row in rows if row["event"] == "completed")


def test_transport_failure_keeps_durable_reservation(tmp_path):
    shared = ledger(tmp_path)
    gate = ValidationMiddleware(shared)
    def fails(_):
        # A durable hold exists before the transport gets control.
        assert '"event": "reserved"' in shared.path.read_text()
        raise TimeoutError("uncertain")
    with pytest.raises(TimeoutError):
        gate.handle(request(), fails)
    assert shared.accounted_usd > 0
    assert shared.requests == 1 and len(shared.holds) == 1
    assert "unknown_reserved" in shared.path.read_text()


@pytest.mark.parametrize("changed", [
    {"model": "unconfigured"},
    {"max_tokens": 0},
    {"messages": [{"role": "user", "content": [{"type": "image", "source": {}}]}]},
    {"tools": [{"type": "web_search_20250305", "name": "web_search"}]},
    {"context_management": {}},
    {"messages": []},
    {"messages": [{"role": "user", "content": [{"type": "unknown-remote-block"}]}]},
])
def test_unbounded_shapes_never_send(tmp_path, changed):
    shared = ledger(tmp_path)
    sends = []
    with pytest.raises((BudgetExceeded, ValueError)):
        ValidationMiddleware(shared).handle(request(body(**changed)), lambda _: sends.append(1))
    assert sends == [] and shared.requests == 0


def test_extra_body_cannot_bypass_output_ceiling(tmp_path):
    shared = ledger(tmp_path, max_usd=0.001)
    req = request()
    req.options.extra_json = {"max_tokens": 1_000_000}
    with pytest.raises(BudgetExceeded):
        ValidationMiddleware(shared).handle(req, lambda _: pytest.fail("sent"))
    assert shared.requests == 0


def test_stream_is_not_consumed_or_mistaken_for_zero_cost(tmp_path):
    shared = ledger(tmp_path)
    req = request()
    req.stream = True
    res = response()
    res.parse = lambda: pytest.fail("stream consumed")
    assert ValidationMiddleware(shared).handle(req, lambda _: res) is res
    assert shared.accounted_usd > 0 and len(shared.holds) == 1


def test_missing_usage_keeps_hold(tmp_path):
    shared = ledger(tmp_path)
    ticket = shared.reserve(body())
    shared.reconcile(ticket, {"id": "missing-meter"})
    assert shared.accounted_usd > 0 and len(shared.holds) == 1


def test_fresh_process_cannot_reset_an_attempt(tmp_path):
    ledger(tmp_path)
    with pytest.raises(FileExistsError):
        ledger(tmp_path)


def test_retries_are_rejected_before_transport(tmp_path):
    shared = ledger(tmp_path)
    req = request()
    req.retries_taken = 1
    with pytest.raises(BudgetExceeded, match="retries"):
        ValidationMiddleware(shared).handle(req, lambda _: pytest.fail("retry sent"))
    assert shared.requests == 0


def test_count_tokens_is_separate_from_inference(tmp_path):
    shared = ledger(tmp_path)
    req = request()
    req.path = "/v1/messages/count_tokens"
    assert ValidationMiddleware(shared).handle(req, lambda _: "counted") == "counted"
    assert shared.requests == 0
    assert '"event": "count_tokens"' in shared.path.read_text()


def test_cache_write_reservation_includes_full_output_and_uplift(tmp_path):
    spec = model().model_copy(update={"data_zone": True})
    manifest = {"attempt_id": "cache", "max_usd": 0.05, "max_requests": 1,
                "max_input_tokens": 12000, "receipt_path": str(tmp_path / "cache.jsonl")}
    shared = ValidationLedger(manifest, [spec])
    shared.reserve(body(system=[{"type": "text", "text": "prefix", "cache_control": {"type": "ephemeral"}}]))
    reserved = json.loads(shared.path.read_text().splitlines()[-1])
    assert reserved["reserved_usd"] == pytest.approx(
        (reserved["input_bound"] * 0.2 + 100 * 0.5) / 1_000_000 * 1.1)


@pytest.mark.asyncio
async def test_async_shares_allowance_and_records_real_usage(tmp_path):
    shared = ledger(tmp_path, max_requests=1)
    async def call(_):
        res = response()
        value = res.parse()
        async def parse():
            return value
        res.parse = parse
        return res
    await ValidationMiddleware(shared).handle_async(request(), call)
    with pytest.raises(BudgetExceeded):
        await ValidationMiddleware(shared).handle_async(request(), call)
    assert shared.requests == 1 and not shared.holds


def test_opt_in_is_inert_when_absent(monkeypatch):
    monkeypatch.delenv("FSI_WORKSHOP_VALIDATION_BUDGET", raising=False)
    options = {}
    assert validation_client_options(5, options) == 5 and options == {}
    assert validation_raw_call(body(), lambda: "unmodified") == "unmodified"


def test_actual_sdk_middleware_and_parsed_response(tmp_path):
    import httpx2
    from anthropic import AnthropicFoundry

    shared = ledger(tmp_path, max_requests=1)
    sent = []
    def serve(req):
        sent.append(json.loads(req.content))
        return httpx2.Response(200, headers={"request-id": "req_actual"}, json={
            "id": "msg_actual", "type": "message", "role": "assistant",
            "model": "claude-haiku-5-5", "content": [{"type": "text", "text": "OK"}],
            "stop_reason": "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 20, "output_tokens": 10},
        })
    with AnthropicFoundry(
        base_url="https://validation.invalid/anthropic", azure_ad_token_provider=lambda: "test-token",
        max_retries=0, middleware=[ValidationMiddleware(shared)],
        http_client=httpx2.Client(transport=httpx2.MockTransport(serve)),
    ) as client:
        message = client.messages.create(**body())
        assert message.content[0].text == "OK"
        # Parsing within middleware must not consume the caller's response.
        assert message.usage.input_tokens == 20
        with pytest.raises(BudgetExceeded):
            client.messages.create(**body())
    assert len(sent) == 1 and not shared.holds
    assert "req_actual" in shared.path.read_text()


def test_actual_sdk_429_is_one_send_and_keeps_hold(tmp_path):
    import httpx2
    from anthropic import AnthropicFoundry, RateLimitError

    shared = ledger(tmp_path)
    sent = []
    def serve(req):
        sent.append(req)
        return httpx2.Response(429, json={"type": "error", "error": {
            "type": "rate_limit_error", "message": "unit quota"}})
    with AnthropicFoundry(
        base_url="https://validation.invalid/anthropic", azure_ad_token_provider=lambda: "test-token",
        max_retries=0, middleware=[ValidationMiddleware(shared)],
        http_client=httpx2.Client(transport=httpx2.MockTransport(serve)),
    ) as client, pytest.raises(RateLimitError):
        client.messages.create(**body())
    assert len(sent) == 1 and shared.requests == 1
    assert shared.accounted_usd > 0 and len(shared.holds) == 1


def test_cached_request_without_cache_meters_keeps_hold(tmp_path):
    shared = ledger(tmp_path)
    ticket = shared.reserve(body(system=[{"type": "text", "text": "prefix",
                                          "cache_control": {"type": "ephemeral"}}]))
    shared.reconcile(ticket, {"usage": {"input_tokens": 5, "output_tokens": 3}})
    assert ticket in shared.holds
    assert "cached request omitted cache usage" in shared.path.read_text()


def test_real_factory_forces_zero_retries(tmp_path, monkeypatch):
    import httpx2

    from fsi_workshop.clients import build_client
    from fsi_workshop.config import FoundrySpec

    shared = ledger(tmp_path)
    monkeypatch.setattr("fsi_workshop.validation_budget.validation_ledger", lambda: shared)
    monkeypatch.setattr("fsi_workshop.clients.token_provider", lambda _: lambda: "test-token")
    monkeypatch.setattr("fsi_workshop.clients.assert_no_key_credentials", lambda: None)
    with build_client(FoundrySpec(resource="validation"), max_retries=7,
                      http_client=httpx2.Client(transport=httpx2.MockTransport(
                          lambda _: pytest.fail("constructor must not send")))) as client:
        assert client.max_retries == 0
        assert isinstance(client.middleware[-1], ValidationMiddleware)

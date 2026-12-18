"""The opt-in release ledger must deny before send and retain uncertain spend."""

import contextlib
import json
from types import SimpleNamespace

import pytest

from fsi_workshop.budget import BudgetExceeded
from fsi_workshop.config import ModelSpec
from fsi_workshop.validation_budget import (
    TOOL_SEARCH_MAX_PASSES,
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


def _png_b64():
    import base64
    import struct
    import zlib

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(b"\x00\xff\xff\xff")) + chunk(b"IEND", b""))
    return base64.b64encode(png).decode("ascii")


def _pdf_b64(pages=1, extra=b""):
    import base64
    kids = b" ".join(b"%d 0 R" % (3 + i) for i in range(pages))
    pdf = (b"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
           b"2 0 obj << /Type /Pages /Kids [" + kids + b"] /Count %d >> endobj\n" % pages
           + b"".join(b"%d 0 obj << /Type /Page /Parent 2 0 R >> endobj\n" % (3 + i) for i in range(pages))
           + extra + b"%%EOF\n")
    return base64.b64encode(pdf).decode("ascii")


def _media_body(block):
    return body(messages=[{"role": "user", "content": [block, {"type": "text", "text": "Describe."}]}])


def test_inline_image_is_reserved_at_its_token_bound_not_its_bytes(tmp_path):
    from fsi_workshop.validation_budget import IMAGE_TOKEN_BOUND
    shared = ledger(tmp_path)
    data = _png_b64()
    block = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}}
    shared.reserve(_media_body(block))
    row = [json.loads(r) for r in shared.path.read_text().splitlines()][-1]
    assert row["media_tokens"] == IMAGE_TOKEN_BOUND
    text_only = len(json.dumps(_media_body(block), ensure_ascii=False, sort_keys=True).encode()) - len(data)
    assert row["input_bound"] == text_only + IMAGE_TOKEN_BOUND + 1024
    assert data not in shared.path.read_text()


def test_inline_pdf_is_reserved_per_counted_page(tmp_path):
    from fsi_workshop.validation_budget import IMAGE_TOKEN_BOUND, PDF_PAGE_TEXT_TOKEN_BOUND
    shared = ledger(tmp_path, max_input_tokens=60000, max_usd=1.0)
    block = {"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                             "data": _pdf_b64(pages=3)}}
    shared.reserve(_media_body(block))
    row = [json.loads(r) for r in shared.path.read_text().splitlines()][-1]
    assert row["media_tokens"] == 3 * (IMAGE_TOKEN_BOUND + PDF_PAGE_TEXT_TOKEN_BOUND)


@pytest.mark.parametrize("block", [
    {"type": "image", "source": {"type": "url", "url": "https://example.invalid/x.png"}},
    {"type": "image", "source": {"type": "base64", "media_type": "image/tiff", "data": "AAAA"}},
    {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "not base64!"}},
    {"type": "image", "source": {"type": "file", "file_id": "file_123"}},
    {"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                    "data": _pdf_b64(extra=b"9 0 obj << /Type /ObjStm >> endobj\n")}},
    {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": _pdf_b64(pages=21)}},
    {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": "SGVsbG8="}},
    {"type": "document", "source": {"type": "url", "url": "https://example.invalid/x.pdf"}},
])
def test_unbounded_or_uncountable_media_never_sends(tmp_path, block):
    shared = ledger(tmp_path, max_input_tokens=10**6, max_usd=10.0)
    sends = []
    with pytest.raises(BudgetExceeded):
        ValidationMiddleware(shared).handle(request(_media_body(block)), lambda _: sends.append(1))
    assert sends == [] and shared.requests == 0


def test_media_bound_still_respects_the_manifest_input_ceiling(tmp_path):
    shared = ledger(tmp_path, max_input_tokens=4000)
    block = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": _png_b64()}}
    with pytest.raises(BudgetExceeded, match="input bound"):
        shared.reserve(_media_body(block))


SEARCH_TOOL = {"type": "tool_search_tool_regex_20251119", "name": "tool_search_tool_regex"}
DEFERRED_TOOL = {"name": "get_alert", "description": "Synthetic alert lookup", "defer_loading": True,
                 "input_schema": {"type": "object", "properties": {"alert_id": {"type": "string"}}}}


@pytest.mark.parametrize("kind", [
    "tool_search_tool_regex_20251119", "tool_search_tool_bm25_20251119",
    "tool_search_tool_regex", "tool_search_tool_bm25",
])
def test_tool_search_reserves_ten_full_inputs_and_one_output_before_dispatch(tmp_path, kind):
    shared = ledger(tmp_path)
    payload = body(tools=[{"type": kind, "name": "tool_search"}, DEFERRED_TOOL])
    input_bound = len(json.dumps(payload, sort_keys=True).encode()) + 1024

    def send(_):
        row = json.loads(shared.path.read_text().splitlines()[-1])
        assert row["event"] == "reserved" and row["input_bound"] == input_bound
        assert row["input_passes"] == TOOL_SEARCH_MAX_PASSES == 10
        assert shared.accounted_usd == row["reserved_usd"] == pytest.approx(
            (input_bound * 10 * 0.1 + 100 * 0.5) / 1_000_000)
        return response()

    ValidationMiddleware(shared).handle(request(payload), send)
    assert shared.requests == 1 and not shared.holds


def test_search_denied_when_only_one_input_would_fit(tmp_path):
    shared = ledger(tmp_path, max_usd=0.0005)
    payload = body(tools=[SEARCH_TOOL, DEFERRED_TOOL])
    with pytest.raises(BudgetExceeded, match="aggregate"):
        ValidationMiddleware(shared).handle(request(payload), lambda _: pytest.fail("sent"))
    assert shared.requests == 0


def test_custom_tools_alone_keep_one_pass(tmp_path):
    shared = ledger(tmp_path)
    shared.reserve(body(tools=[DEFERRED_TOOL]))
    assert json.loads(shared.path.read_text().splitlines()[-1])["input_passes"] == 1


@pytest.mark.parametrize("tools", [
    [SEARCH_TOOL, {"type": "web_search_20250305", "name": "web_search"}],
    [{"type": "tool_search_tool_regex_latest", "name": "tool_search"}],
    [{"type": "code_execution_20250825", "name": "code_execution"}],
    "not-a-list",
    ["not-a-dict"],
])
def test_other_server_tools_still_never_send(tmp_path, tools):
    shared = ledger(tmp_path)
    with pytest.raises(BudgetExceeded):
        ValidationMiddleware(shared).handle(request(body(tools=tools)), lambda _: pytest.fail("sent"))
    assert shared.requests == 0


def test_single_message_iteration_reconciles_once(tmp_path):
    shared = ledger(tmp_path)
    ticket = shared.reserve(body())
    usage = {"input_tokens": 30, "output_tokens": 10}
    shared.reconcile(ticket, {"usage": {**usage, "iterations": [{"type": "message", **usage}]}})
    assert not shared.holds
    assert shared.accounted_usd == pytest.approx((30 * 0.1 + 10 * 0.5) / 1_000_000)


@pytest.mark.parametrize(("tools", "kind"), [([SEARCH_TOOL], "compaction"), ([], "message")])
def test_unsupported_or_inconsistent_iteration_still_stops(tmp_path, tools, kind):
    shared = ledger(tmp_path)
    ticket = shared.reserve(body(tools=tools))
    usage = {"input_tokens": 30, "output_tokens": 10, "iterations": [
        {"type": kind, "input_tokens": 1, "output_tokens": 2}
    ]}
    with pytest.raises(BudgetExceeded, match="unsupported usage iteration|disagrees"):
        shared.reconcile(ticket, {"usage": usage})
    assert ticket in shared.holds
    assert json.loads(shared.path.read_text().splitlines()[-1])["event"] == "unknown_reserved"


@pytest.mark.parametrize("passes", [2, 10])
def test_search_reconciles_sum_of_message_iterations_once(tmp_path, passes):
    shared = ledger(tmp_path)
    ticket = shared.reserve(body(tools=[SEARCH_TOOL, DEFERRED_TOOL]))
    rows = [{"type": "message", "input_tokens": i, "output_tokens": 3,
             "cache_creation_input_tokens": 2, "cache_read_input_tokens": 1}
            for i in range(1, passes + 1)]
    shared.reconcile(ticket, {"usage": {**rows[-1], "iterations": rows}})
    receipt = json.loads(shared.path.read_text().splitlines()[-1])
    inputs = sum(range(1, passes + 1))
    assert receipt["event"] == "completed" and not shared.holds
    assert receipt["observed_passes"] == passes
    assert receipt["usage"] == {"input_tokens": inputs, "output_tokens": 3 * passes,
                                "cache_creation_input_tokens": 2 * passes, "cache_read_input_tokens": passes}
    assert shared.accounted_usd == pytest.approx(
        (inputs * 0.1 + passes * (3 * 0.5 + 2 * 0.125 + 0.1)) / 1_000_000)


@pytest.mark.parametrize(("tools", "reserved"), [([DEFERRED_TOOL], 1), ([SEARCH_TOOL, DEFERRED_TOOL], 10)])
def test_more_passes_than_reserved_stops_attempt_even_if_tokens_are_cheap(tmp_path, tools, reserved):
    shared = ledger(tmp_path)
    ticket = shared.reserve(body(tools=tools))
    hold = shared.accounted_usd
    usage = {"input_tokens": 1, "output_tokens": 1, "iterations": [
        {"type": "message", "input_tokens": 1, "output_tokens": 1} for _ in range(reserved + 1)
    ]}
    with pytest.raises(BudgetExceeded, match="^more sampling passes than reserved; stop and record$"):
        shared.reconcile(ticket, {"id": "msg", "usage": usage})
    assert shared.accounted_usd == hold and ticket in shared.holds
    record = json.loads(shared.path.read_text().splitlines()[-1])
    assert record["event"] == "unknown_reserved" and record["observed_passes"] == reserved + 1
    assert record["input_passes"] == reserved and record["response_id"] == "msg"
    with pytest.raises(BudgetExceeded, match="more sampling passes"):
        ValidationMiddleware(shared).handle(request(), lambda _: pytest.fail("continued after stop"))
    assert shared.requests == 1


@pytest.mark.parametrize("bad", [
    {"type": "message", "input_tokens": -1, "output_tokens": 1},
    {"type": "message", "input_tokens": True, "output_tokens": 1},
    {"type": "message", "input_tokens": 1},
    {"type": "message", "input_tokens": 1, "output_tokens": 1,
     "cache_creation": {"ephemeral_1h_input_tokens": 1}},
])
def test_uncertain_search_iteration_keeps_reservation(tmp_path, bad):
    shared = ledger(tmp_path)
    ticket = shared.reserve(body(tools=[SEARCH_TOOL]))
    hold = shared.accounted_usd
    good = {"type": "message", "input_tokens": 5, "output_tokens": 3}
    shared.reconcile(ticket, {"usage": {**good, "iterations": [bad, good]}})
    assert shared.accounted_usd == hold and ticket in shared.holds
    assert json.loads(shared.path.read_text().splitlines()[-1])["event"] == "unknown_reserved"


def _sse(*events):
    return [f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode() for e in events]


_STREAM_EVENTS = (
    {"type": "message_start", "message": {
        "id": "msg_stream", "type": "message", "role": "assistant", "model": "claude-haiku-5-5",
        "content": [], "stop_reason": None, "stop_sequence": None,
        "usage": {"input_tokens": 21, "output_tokens": 1}}},
    {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
    {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "OK"}},
    {"type": "content_block_stop", "index": 0},
    {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
     "usage": {"output_tokens": 7}},
    {"type": "message_stop"},
)


def _stream_client(shared, chunks, *, fail_after=None, headers=None):
    import httpx2
    from anthropic import AnthropicFoundry

    class Body(httpx2.SyncByteStream):
        def __iter__(self):
            for index, chunk in enumerate(chunks):
                if fail_after is not None and index == fail_after:
                    raise httpx2.ReadError("unit stream dropped")
                yield chunk

    def serve(req):
        return httpx2.Response(200, headers={"content-type": "text/event-stream",
                                             "request-id": "req_stream", **(headers or {})},
                               stream=Body())
    return AnthropicFoundry(
        base_url="https://validation.invalid/anthropic", azure_ad_token_provider=lambda: "test-token",
        max_retries=0, middleware=[ValidationMiddleware(shared)],
        http_client=httpx2.Client(transport=httpx2.MockTransport(serve)))


def _journal(shared):
    return [json.loads(line) for line in shared.path.read_text().splitlines() if line.strip()]


def test_complete_stream_records_completion_but_keeps_hold(tmp_path):
    shared = ledger(tmp_path)
    with _stream_client(shared, _sse(*_STREAM_EVENTS)) as client:
        with client.messages.stream(**body()) as stream:
            final = stream.get_final_message()
    assert final.content[0].text == "OK" and final.stop_reason == "end_turn"
    observed = [e for e in _journal(shared) if e["event"] == "stream_observed"]
    assert len(observed) == 1
    seen = observed[0]
    assert seen["complete"] is True and seen["stop_reason"] == "end_turn" and seen["http_status"] == 200
    assert seen["usage"] == {"input_tokens": 21, "output_tokens": 7}
    assert seen["request_id"] == "req_stream" and seen["response_id"] == "msg_stream"
    # Completion evidence never reconciles cost: the full hold stays unknown.
    assert len(shared.holds) == 1 and shared.accounted_usd > 0
    assert not any(e["event"] == "completed" for e in _journal(shared))


def test_interrupted_stream_is_recorded_incomplete(tmp_path):
    import httpx2
    from anthropic import APIConnectionError

    shared = ledger(tmp_path)
    with _stream_client(shared, _sse(*_STREAM_EVENTS), fail_after=3) as client, \
            pytest.raises((httpx2.ReadError, APIConnectionError)):
        with client.messages.stream(**body()) as stream:
            stream.get_final_message()
    observed = [e for e in _journal(shared) if e["event"] == "stream_observed"]
    assert len(observed) == 1 and observed[0]["complete"] is False
    assert observed[0]["error"] and observed[0]["stop_reason"] is None
    assert len(shared.holds) == 1


def test_stream_closed_before_message_stop_is_incomplete(tmp_path):
    shared = ledger(tmp_path)
    with _stream_client(shared, _sse(*_STREAM_EVENTS)) as client:
        with client.messages.stream(**body()) as stream:
            next(iter(stream))
    observed = [e for e in _journal(shared) if e["event"] == "stream_observed"]
    assert len(observed) == 1 and observed[0]["complete"] is False


def test_stream_error_event_is_never_complete(tmp_path):
    from anthropic import APIStatusError

    shared = ledger(tmp_path)
    events = (*_STREAM_EVENTS[:3], {"type": "error", "error": {"type": "overloaded_error",
                                                               "message": "unit"}},
              {"type": "message_stop"})
    with _stream_client(shared, _sse(*events)) as client, pytest.raises(APIStatusError):
        with client.messages.stream(**body()) as stream:
            stream.get_final_message()
    observed = [e for e in _journal(shared) if e["event"] == "stream_observed"]
    assert len(observed) == 1 and observed[0]["complete"] is False and observed[0]["error"]


def test_encoded_stream_is_not_parsed_so_not_complete(tmp_path):
    shared = ledger(tmp_path)
    with _stream_client(shared, _sse(*_STREAM_EVENTS), headers={"content-encoding": "br"}) as client:
        # The undecodable unit body may raise; only the journal matters here.
        with contextlib.suppress(Exception), client.messages.stream(**body()) as stream:
            stream.get_final_message()
    observed = [e for e in _journal(shared) if e["event"] == "stream_observed"]
    assert all(e["complete"] is False and e["parsed"] is False for e in observed)


async def test_async_complete_stream_records_completion(tmp_path):
    import httpx2
    from anthropic import AsyncAnthropicFoundry

    shared = ledger(tmp_path)
    chunks = _sse(*_STREAM_EVENTS)

    class Body(httpx2.AsyncByteStream):
        async def __aiter__(self):
            for chunk in chunks:
                yield chunk

    async def serve(req):
        return httpx2.Response(200, headers={"content-type": "text/event-stream"}, stream=Body())
    async with AsyncAnthropicFoundry(
        base_url="https://validation.invalid/anthropic", azure_ad_token_provider=lambda: "test-token",
        max_retries=0, middleware=[ValidationMiddleware(shared)],
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(serve)),
    ) as client:
        async with client.messages.stream(**body()) as stream:
            final = await stream.get_final_message()
    assert final.stop_reason == "end_turn"
    observed = [e for e in _journal(shared) if e["event"] == "stream_observed"]
    assert len(observed) == 1 and observed[0]["complete"] is True and len(shared.holds) == 1


def _events(tmp_path):
    return [json.loads(line) for line in (tmp_path / "receipt.jsonl").read_text().splitlines()]


def test_realtime_response_reserves_before_send_and_reconciles_with_its_id(tmp_path):
    shared = ledger(tmp_path)
    ticket = shared.reserve_bound("test-haiku", 6000, 192, source="voice_realtime_response")
    hold = shared.accounted_usd
    assert hold == pytest.approx((6000 * 0.1 + 192 * 0.5) / 1e6)
    shared.reconcile_external(ticket, "resp_1", {"input_tokens": 250, "output_tokens": 30,
                                                 "cache_read_input_tokens": 1200,
                                                 "cache_creation_input_tokens": 0})
    completed = _events(tmp_path)[-1]
    assert completed["event"] == "completed" and completed["response_id"] == "resp_1"
    assert completed["usage"]["cache_read_input_tokens"] == 1200
    assert shared.holds == {} and shared.accounted_usd == pytest.approx(completed["estimated_usd"])


def test_realtime_response_without_claude_usage_keeps_its_reservation(tmp_path):
    shared = ledger(tmp_path)
    ticket = shared.reserve_bound("test-haiku", 6000, 192, source="voice_realtime_response")
    shared.reconcile_external(ticket, "resp_2", None, reason="speech meters only")
    unknown = _events(tmp_path)[-1]
    assert unknown["event"] == "unknown_reserved" and unknown["response_id"] == "resp_2"
    assert shared.accounted_usd > 0 and ticket in shared.holds


def test_realtime_reservation_respects_model_and_aggregate_ceilings(tmp_path):
    shared = ledger(tmp_path, max_requests=1)
    with pytest.raises(BudgetExceeded, match="unconfigured"):
        shared.reserve_bound("other", 6000, 192, source="voice")
    shared.reserve_bound("test-haiku", 6000, 192, source="voice")
    with pytest.raises(BudgetExceeded, match="ceiling"):
        shared.reserve_bound("test-haiku", 6000, 192, source="voice")

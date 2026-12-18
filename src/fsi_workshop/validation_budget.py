"""Opt-in, per-process Claude reservations for a recorded validation attempt.

Set ``FSI_WORKSHOP_VALIDATION_BUDGET`` to a JSON manifest containing
``attempt_id``, ``max_usd``, ``max_requests``, ``max_input_tokens`` and an
absolute ``receipt_path``. Both shared client factories use the same ledger.
The receipt must be new: a second process cannot silently reset the allowance.
This covers direct Messages requests, including raw requests made through
``validation_raw_call``. Remote agent loops and CLI subprocesses need their own
reservation; this module does not claim to intercept them.

Text inputs reserve one token per serialized UTF-8 byte plus 1,024 framing
tokens. Inline base64 images (PNG, JPEG, GIF, WebP) and inline base64 PDFs are
reserved with a fixed per-image and per-page token bound instead of their
encoded bytes (see ``IMAGE_TOKEN_BOUND``). URL and file references, other media,
compaction and hidden-history requests are denied before transmission.

Regex and BM25 tool search reserve the full input for 10 sampling passes plus
one output cap. The SDK exposes no pass-limit field. Ten passes is a budgeting
assumption, not a service guarantee. If the receipt shows more passes, the
attempt stops with the cost unknown. Other server tools are denied before sending.

Streams keep their full reservation. Reconcile their usage separately from
the notebook's final-message receipt.
A successful stream is observed without being consumed: when the caller closes
it, a ``stream_observed`` event records whether ``message_stop`` arrived, the
stop reason and the usage the stream reported. That is transport and completion
evidence only; the cost hold stays unknown.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import math
import os
import re
import threading
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from typing import Any, TypeVar

import httpx2
from anthropic import Middleware

from fsi_workshop.budget import BudgetExceeded, estimate_usd
from fsi_workshop.config import ModelSpec, get_config

ENVIRONMENT_VARIABLE = "FSI_WORKSHOP_VALIDATION_BUDGET"
_T = TypeVar("_T")
_MODEL = re.compile(r"claude-(?:opus|sonnet|haiku)-(\d+)[.-](\d+)(?:\D|$)")
_HIDDEN = {"context_management", "task_budget", "container", "mcp_servers", "thread_id"}
# Upper bounds for inline media. The API downsizes an image so its long edge
# and pixel count stay under a fixed limit, and bills about (width*height)/750
# tokens; even the high-resolution limit stays under 5,000 tokens, so 6,400 is
# a safe ceiling per image. Each PDF page is sent as an image plus its extracted
# text; the text bound is generous for a page. Pages are counted from the
# decoded file; a PDF whose pages cannot be counted (object streams) is denied.
# Underestimates are still caught after the send by ``reconcile``.
IMAGE_TOKEN_BOUND = 6400
PDF_PAGE_TEXT_TOKEN_BOUND = 8000
PDF_MAX_PAGES = 20
MEDIA_MAX_DECODED_BYTES = 5 * 1024 * 1024
_IMAGE_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}
_PDF_PAGE = re.compile(rb"/Type\s*/Page(?![A-Za-z])")
_UNBOUNDED_TYPES = {"image", "image_url", "file", "base64", "url", "audio", "video"}
# Assumed input passes per tool-search request. Neither SDK variant enforces it.
TOOL_SEARCH_MAX_PASSES = 10
_FRAMING_TOKENS = 1024
_ITERATION_OVERRUN = "more sampling passes than reserved; stop and record"
_TOOL_SEARCH = re.compile(r"tool_search_tool_(?:regex|bm25)(?:_\d{8})?")
_MESSAGE_FIELDS = {"model", "max_tokens", "messages", "system", "tools", "tool_choice",
                   "thinking", "output_config", "stop_sequences", "metadata", "stream",
                   "temperature", "top_p", "top_k"}


def _positive_integer(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _finite_nonnegative(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite nonnegative number")
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{name} must be a finite nonnegative number")
    return result


def _decoded_media(source: Any, allowed: set[str]) -> tuple[bytes, str] | None:
    """Decoded bytes of a valid inline base64 source, or ``None`` if not one."""
    if not isinstance(source, dict) or source.get("type") != "base64":
        return None
    media_type, data = source.get("media_type"), source.get("data")
    if media_type not in allowed or not isinstance(data, str) or not data:
        return None
    if len(data) > (MEDIA_MAX_DECODED_BYTES * 4) // 3 + 4:
        raise BudgetExceeded("validation media exceeds the inline size bound")
    try:
        raw = base64.b64decode(data, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise BudgetExceeded("validation media is not valid base64") from exc
    if not raw or len(raw) > MEDIA_MAX_DECODED_BYTES:
        raise BudgetExceeded("validation media exceeds the inline size bound")
    return raw, data


def _media_tokens(block: dict[str, Any]) -> tuple[int, int] | None:
    """(reserved tokens, encoded characters replaced) for a bounded media block."""
    kind, source = block.get("type"), block.get("source")
    if kind == "image":
        decoded = _decoded_media(source, _IMAGE_TYPES)
        if decoded is None:
            return None
        return IMAGE_TOKEN_BOUND, len(decoded[1])
    if kind == "document":
        decoded = _decoded_media(source, {"application/pdf"})
        if decoded is None:
            return None
        raw, data = decoded
        if not raw.startswith(b"%PDF-") or b"/ObjStm" in raw:
            raise BudgetExceeded("validation cannot count the pages of this PDF")
        pages = len(_PDF_PAGE.findall(raw))
        if not 1 <= pages <= PDF_MAX_PAGES:
            raise BudgetExceeded("validation PDF page count is outside the bound")
        return pages * (IMAGE_TOKEN_BOUND + PDF_PAGE_TEXT_TOKEN_BOUND), len(data)
    return None


def _text_only(value: Any) -> None:
    if isinstance(value, dict):
        if _media_tokens(value) is not None:
            return  # Counted by ``_content_boundable``.
        kind = value.get("type")
        if isinstance(kind, str) and kind in _UNBOUNDED_TYPES:
            raise BudgetExceeded("validation requires a separate bound for media or remote content")
        for child in value.values():
            _text_only(child)
    elif isinstance(value, list):
        for child in value:
            _text_only(child)


def _content_boundable(content: Any) -> tuple[int, int]:
    """Validate content; return (media tokens, encoded media characters)."""
    tokens = replaced = 0
    if isinstance(content, str):
        return tokens, replaced
    if not isinstance(content, list):
        raise BudgetExceeded("validation requires explicit text content")
    for block in content:
        if not isinstance(block, dict):
            raise BudgetExceeded("validation requires explicit content blocks")
        kind = block.get("type")
        if kind == "text" and isinstance(block.get("text"), str):
            continue
        if kind == "thinking" and isinstance(block.get("thinking"), str):
            continue
        if kind == "tool_use" and isinstance(block.get("input"), dict):
            continue  # The complete custom tool arguments are in the envelope.
        if kind in {"tool_result", "search_result"}:
            inner = _content_boundable(block.get("content", ""))
            tokens, replaced = tokens + inner[0], replaced + inner[1]
            continue
        media = _media_tokens(block)
        if media is not None:
            tokens, replaced = tokens + media[0], replaced + media[1]
            continue
        if kind == "document":
            source = block.get("source")
            if isinstance(source, dict):
                if source.get("type") == "text" and isinstance(source.get("data"), str):
                    continue
                if source.get("type") == "content":
                    inner = _content_boundable(source.get("content"))
                    tokens, replaced = tokens + inner[0], replaced + inner[1]
                    continue
        raise BudgetExceeded("validation needs a separate bound for this content block")
    return tokens, replaced


def _encoded_request(body: dict[str, Any]) -> bytes:
    try:
        return json.dumps(body, ensure_ascii=False, allow_nan=False, sort_keys=True).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise BudgetExceeded("validation cannot bound this request body") from exc


def text_input_estimate(body: dict[str, Any]) -> int:
    """Estimate one pass over a text request, including every deferred definition."""
    return len(_encoded_request(body)) + _FRAMING_TOKENS


def bounded_tool_passes(tools: Any) -> int:
    """Reserve one pass for client tools or ten for a request with tool search."""
    if not isinstance(tools, list):
        raise BudgetExceeded("validation requires an explicit tools list")
    passes = 1
    for tool in tools:
        if not isinstance(tool, dict):
            raise BudgetExceeded("validation needs a separate reservation for server tools")
        kind = tool.get("type", "custom")
        if kind == "custom":
            continue
        if isinstance(kind, str) and _TOOL_SEARCH.fullmatch(kind):
            passes = TOOL_SEARCH_MAX_PASSES
            continue  # Still validate the remaining tools.
        raise BudgetExceeded("validation needs a separate reservation for server tools")
    return passes


_USAGE_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens",
               "cache_read_input_tokens")


def message_usage_rows(usage: dict[str, Any], *, cached: bool = False) -> list[dict[str, int]]:
    """Use the individual sampling passes when reported, otherwise the message totals."""
    iterations = usage.get("iterations")
    if iterations is not None and not isinstance(iterations, list):
        raise BudgetExceeded("invalid usage iterations")
    rows = []
    for item in iterations or [usage]:
        if not isinstance(item, dict) or (iterations and item.get("type") != "message"):
            raise BudgetExceeded("unsupported usage iteration")
        values: dict[str, int] = {}
        for key in _USAGE_KEYS:
            value = item.get(key)
            if value is None and key.startswith("cache_"):
                if cached:
                    raise ValueError("cached request omitted cache usage")
                value = 0
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError("missing or invalid usage")
            values[key] = value
        rows.append(values)
    return rows


def _payload(request: Any) -> dict[str, Any]:
    body = request.json
    if not isinstance(body, Mapping):
        raise BudgetExceeded("validation requires an explicit JSON Messages body")
    result = dict(body)
    extra = getattr(request.options, "extra_json", None)
    if extra is not None:
        if not isinstance(extra, Mapping):
            raise BudgetExceeded("validation cannot bound a non-object extra_body")
        result.update(extra)  # SDK merges extra_body over the ordinary request.
    return result


class ValidationLedger:
    """An aggregate allowance with durable pre-send holds and private receipts."""

    def __init__(self, manifest: dict[str, Any], models: list[ModelSpec]) -> None:
        self.attempt_id = manifest["attempt_id"]
        if not isinstance(self.attempt_id, str) or not self.attempt_id.strip():
            raise ValueError("attempt_id must be nonempty")
        self.max_usd = _finite_nonnegative(manifest["max_usd"], "max_usd")
        self.max_requests = _positive_integer(manifest["max_requests"], "max_requests")
        self.max_input_tokens = _positive_integer(manifest["max_input_tokens"], "max_input_tokens")
        self.models = {model.deployment: model for model in models if model.provider == "anthropic"}
        for model in self.models.values():
            matched = _MODEL.search(model.model_id)
            if not matched or tuple(map(int, matched.groups())) < (5, 5):
                raise ValueError("validation requires configured Claude model identity 5.5 or later")
            if model.input_cost_per_mtok <= 0 or model.output_cost_per_mtok <= 0:
                raise ValueError("validation requires positive input and output model rates")
            for key, value in model.model_dump().items():
                if "cost_per_mtok" in key or key == "data_zone_uplift":
                    _finite_nonnegative(value, key)
        if not self.models:
            raise ValueError("validation requires a configured Claude model")
        # An intentional nonexistent deployment can be tested only when explicitly
        # listed by the dispatch manifest. Reserve its upper bound at the highest
        # configured model price, in case a deployment unexpectedly exists.
        self.negative_deployments = manifest.get("negative_deployments", [])
        if not isinstance(self.negative_deployments, list) or any(
            not isinstance(item, str) for item in self.negative_deployments
        ):
            raise ValueError("negative_deployments must be a list of strings")
        self.path = Path(manifest["receipt_path"])
        if not self.path.is_absolute():
            raise ValueError("receipt_path must be absolute")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.requests = 0
        self.accounted_usd = 0.0
        self.holds: dict[int, tuple[ModelSpec, float, int]] = {}
        self._stopped = False
        self.cached_tickets: set[int] = set()
        # Exclusive creation prevents a restarted kernel or SDK child from
        # resetting an allowance that already paid for a request.
        with self.path.open("x", encoding="utf-8") as handle:
            handle.write("")
        self._write({"event": "started", "max_usd": self.max_usd,
                     "max_requests": self.max_requests, "pid": os.getpid()})

    def _write(self, row: dict[str, Any]) -> None:
        entry = {"attempt_id": self.attempt_id,
                 "utc": datetime.now(UTC).isoformat(), **row}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, allow_nan=False, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())

    def reserve(self, body: dict[str, Any]) -> int:
        if _HIDDEN.intersection(body):
            raise BudgetExceeded("validation needs a separate bound for hidden history or server iterations")
        if set(body) - _MESSAGE_FIELDS:
            raise BudgetExceeded("validation refuses unsupported Messages options")
        if not isinstance(body.get("messages"), list) or not body["messages"]:
            raise BudgetExceeded("validation requires the complete nonempty message history")
        media_tokens, media_chars = _content_boundable(body.get("system", ""))
        for message in body["messages"]:
            if not isinstance(message, dict):
                raise BudgetExceeded("validation requires explicit message objects")
            tokens, chars = _content_boundable(message.get("content"))
            media_tokens, media_chars = media_tokens + tokens, media_chars + chars
        passes = bounded_tool_passes(body.get("tools", []))
        _text_only(body)
        output_tokens = _positive_integer(body.get("max_tokens"), "max_tokens")
        encoded = _encoded_request(body)
        # Inline media is reserved at its token bound, not its base64 length.
        input_tokens = len(encoded) - media_chars + media_tokens + _FRAMING_TOKENS
        if input_tokens > self.max_input_tokens:
            raise BudgetExceeded("validation input bound exceeds the dispatch manifest")
        deployment = body.get("model")
        if not isinstance(deployment, str) or not deployment:
            raise BudgetExceeded("validation requires an explicit model deployment")
        model = self.models.get(deployment)
        candidates = [model] if model is not None else list(self.models.values())
        if model is None and deployment not in self.negative_deployments:
            raise BudgetExceeded("validation refuses an unconfigured model deployment")
        # Reserve the entire prompt as a cache write when cache controls are
        # present, including the 2x input rate of a one-hour cache write.
        cached = b'"cache_control"' in encoded
        def projected(spec: ModelSpec) -> float:
            write_rate = max(spec.cache_write_cost_per_mtok, 2 * spec.input_cost_per_mtok)
            long_write = max(spec.long_context_cache_write_cost_per_mtok,
                             2 * spec.long_context_input_cost_per_mtok)
            priced = spec.model_copy(update={"cache_write_cost_per_mtok": write_rate,
                                             "long_context_cache_write_cost_per_mtok": long_write})
            return estimate_usd(priced, 0 if cached else input_tokens * passes, output_tokens,
                                input_tokens * passes if cached else 0)
        model = max(candidates, key=projected)
        amount = projected(model)
        with self.lock:
            if self._stopped:
                raise BudgetExceeded(_ITERATION_OVERRUN)
            if self.requests >= self.max_requests or self.accounted_usd + amount > self.max_usd:
                self._write({"event": "denied", "reason": "aggregate ceiling",
                             "requests": self.requests, "accounted_usd": self.accounted_usd})
                raise BudgetExceeded("validation aggregate request or USD ceiling reached before send")
            self.requests += 1
            ticket = self.requests
            self.accounted_usd += amount
            self.holds[ticket] = model, amount, passes
            if cached:
                self.cached_tickets.add(ticket)
            self._write({"event": "reserved", "ticket": ticket, "model": deployment,
                         "pricing_model": model.model_id, "model_version": model.model_version,
                         "input_bound": input_tokens, "input_passes": passes,
                         "media_tokens": media_tokens,
                         "max_tokens": output_tokens,
                         "reserved_usd": amount, "accounted_usd": self.accounted_usd,
                         "payload_sha256": hashlib.sha256(encoded).hexdigest()})
            return ticket

    def unknown(self, ticket: int, reason: str, *, status: int | None = None) -> None:
        with self.lock:
            self._write({"event": "unknown_reserved", "ticket": ticket, "reason": reason,
                         "http_status": status, "accounted_usd": self.accounted_usd})

    def stream_observed(self, ticket: int, status: int, observation: dict[str, Any]) -> None:
        """Record what a successful stream showed; its reservation stays held."""
        with self.lock:
            self._write({"event": "stream_observed", "ticket": ticket, "http_status": status,
                         **observation, "accounted_usd": self.accounted_usd})

    def count_operation(self) -> None:
        with self.lock:
            self._write({"event": "count_tokens", "inference": False})

    def reserve_bound(self, deployment: str, input_tokens: int, max_tokens: int, *,
                      source: str) -> int:
        """Hold a request the service sends for us (for example a realtime response).

        No Messages body is visible, so the caller states the bound it enforces.
        """
        model = self.models.get(deployment)
        if model is None:
            raise BudgetExceeded("validation refuses an unconfigured model deployment")
        input_tokens = _positive_integer(input_tokens, "input_tokens")
        max_tokens = _positive_integer(max_tokens, "max_tokens")
        if input_tokens > self.max_input_tokens:
            raise BudgetExceeded("validation input bound exceeds the dispatch manifest")
        amount = estimate_usd(model, input_tokens, max_tokens)
        with self.lock:
            if self._stopped:
                raise BudgetExceeded(_ITERATION_OVERRUN)
            if self.requests >= self.max_requests or self.accounted_usd + amount > self.max_usd:
                self._write({"event": "denied", "reason": "aggregate ceiling",
                             "requests": self.requests, "accounted_usd": self.accounted_usd})
                raise BudgetExceeded("validation aggregate request or USD ceiling reached before send")
            self.requests += 1
            ticket = self.requests
            self.accounted_usd += amount
            self.holds[ticket] = model, amount, 1
            self._write({"event": "reserved", "ticket": ticket, "model": deployment,
                         "pricing_model": model.model_id, "model_version": model.model_version,
                         "input_bound": input_tokens, "input_passes": 1, "media_tokens": 0,
                         "max_tokens": max_tokens, "reserved_usd": amount,
                         "accounted_usd": self.accounted_usd, "source": source})
            return ticket

    def reconcile_external(self, ticket: int, response_id: str | None,
                           usage: Mapping[str, int] | None, *, reason: str = "") -> None:
        """Settle a ``reserve_bound`` hold with the service's response ID and usage.

        ``usage`` is Anthropic-shaped. ``None`` keeps the reservation as unknown.
        """
        if usage is None:
            with self.lock:
                self._write({"event": "unknown_reserved", "ticket": ticket,
                             "reason": reason or "missing usage", "response_id": response_id,
                             "accounted_usd": self.accounted_usd})
            return
        self.reconcile(ticket, {"id": response_id, "usage": dict(usage)})

    def reconcile(self, ticket: int, data: Any, request_id: str | None = None) -> None:
        if hasattr(data, "model_dump"):
            data = data.model_dump()
        usage = data.get("usage") if isinstance(data, dict) else None
        if not isinstance(usage, dict):
            self.unknown(ticket, "missing usage")
            return
        iterations = usage.get("iterations")
        with self.lock:
            model, hold, reserved_passes = self.holds[ticket]
            if isinstance(iterations, list) and len(iterations) > reserved_passes:
                self._stopped = True
                self._write({"event": "unknown_reserved", "ticket": ticket, "reason": _ITERATION_OVERRUN,
                             "observed_passes": len(iterations), "input_passes": reserved_passes,
                             "request_id": request_id, "response_id": data.get("id"),
                             "accounted_usd": self.accounted_usd})
                raise BudgetExceeded(_ITERATION_OVERRUN)
        try:
            rows = message_usage_rows(usage, cached=ticket in self.cached_tickets)
            if reserved_passes == 1 and iterations and any(
                rows[0][key] != (usage.get(key) or 0) for key in _USAGE_KEYS
            ):
                raise BudgetExceeded("single sampling pass disagrees with message usage")
        except BudgetExceeded as exc:
            self.unknown(ticket, str(exc))
            raise
        except ValueError as exc:
            self.unknown(ticket, str(exc))
            return
        for item in [usage, *(iterations or [])]:
            creation = item.get("cache_creation")
            if isinstance(creation, dict) and creation.get("ephemeral_1h_input_tokens"):
                self.unknown(ticket, "one-hour cache receipt needs separate reconciliation")
                return
        # Each pass has its own context length. Sum the prices as well as the meters.
        values = {key: sum(row[key] for row in rows) for key in _USAGE_KEYS}
        actual = sum(estimate_usd(model, row["input_tokens"], row["output_tokens"],
                                  row["cache_creation_input_tokens"], row["cache_read_input_tokens"])
                     for row in rows)
        with self.lock:
            self.holds.pop(ticket)
            self.cached_tickets.discard(ticket)
            self.accounted_usd += actual - hold
            self._write({"event": "completed", "ticket": ticket, "usage": values,
                         "observed_passes": len(iterations) if iterations else None,
                         "estimated_usd": actual, "reserved_usd": hold,
                         "accounted_usd": self.accounted_usd, "request_id": request_id,
                         "response_id": data.get("id"), "model": data.get("model"),
                         "stop_reason": data.get("stop_reason")})
            if actual > hold or self.accounted_usd > self.max_usd:
                raise BudgetExceeded("observed usage exceeded its validation reservation; stop and reconcile")


class _StreamTap:
    """Pass SSE bytes through unchanged and note completion and reported usage."""

    def __init__(self, ledger: ValidationLedger, ticket: int, status: int,
                 request_id: str | None, parse: bool) -> None:
        self.ledger, self.ticket, self.status = ledger, ticket, status
        self.parse, self.buffer, self.done = parse, b"", False
        self.observed: dict[str, Any] = {
            "complete": False, "stop_reason": None, "request_id": request_id,
            "response_id": None, "usage": {}, "sse_events": 0,
            "parsed": parse, "error": None}

    def feed(self, chunk: bytes) -> None:
        if not self.parse:
            return
        self.buffer += chunk
        *lines, self.buffer = self.buffer.split(b"\n")
        for line in lines:
            if not line.startswith(b"data:"):
                continue
            try:
                data = json.loads(line[5:].strip())
            except ValueError:
                continue
            if isinstance(data, dict):
                self._event(data)

    def _event(self, data: dict[str, Any]) -> None:
        self.observed["sse_events"] += 1
        kind = data.get("type")
        if kind == "message_start" and isinstance(data.get("message"), dict):
            self.observed["response_id"] = data["message"].get("id")
            self._usage(data["message"].get("usage"))
        elif kind == "message_delta":
            delta = data.get("delta")
            if isinstance(delta, dict) and delta.get("stop_reason"):
                self.observed["stop_reason"] = delta["stop_reason"]
            self._usage(data.get("usage"))
        elif kind == "message_stop":
            self.observed["complete"] = True
        elif kind == "error":
            self.observed["error"] = str(data.get("error"))[:200]

    def _usage(self, usage: Any) -> None:
        if isinstance(usage, dict):
            for key in _USAGE_KEYS:
                value = usage.get(key)
                if isinstance(value, int) and not isinstance(value, bool):
                    self.observed["usage"][key] = value

    def finish(self, error: BaseException | None = None) -> None:
        if self.done:
            return
        self.done = True
        if error is not None:
            self.observed["error"] = type(error).__name__
        if self.observed["error"]:
            self.observed["complete"] = False
        self.ledger.stream_observed(self.ticket, self.status, self.observed)


class _SyncTap(httpx2.SyncByteStream):
    def __init__(self, inner: Any, tap: _StreamTap) -> None:
        self.inner, self.tap = inner, tap

    def __iter__(self) -> Any:
        try:
            for chunk in self.inner:
                self.tap.feed(chunk)
                yield chunk
        except BaseException as exc:
            self.tap.finish(exc)
            raise

    def close(self) -> None:
        try:
            self.inner.close()
        finally:
            self.tap.finish()


class _AsyncTap(httpx2.AsyncByteStream):
    def __init__(self, inner: Any, tap: _StreamTap) -> None:
        self.inner, self.tap = inner, tap

    async def __aiter__(self) -> Any:
        try:
            async for chunk in self.inner:
                self.tap.feed(chunk)
                yield chunk
        except BaseException as exc:
            self.tap.finish(exc)
            raise

    async def aclose(self) -> None:
        try:
            await self.inner.aclose()
        finally:
            self.tap.finish()


def _tap_stream(ledger: ValidationLedger, ticket: int, response: Any, *, asynchronous: bool) -> None:
    """Wrap a successful stream's byte source; nothing is read here."""
    http = getattr(response, "http_response", None)
    inner = getattr(http, "stream", None)
    wanted = httpx2.AsyncByteStream if asynchronous else httpx2.SyncByteStream
    if http is None or not isinstance(inner, wanted):
        return
    encoding = str(http.headers.get("content-encoding", "identity")).lower()
    tap = _StreamTap(ledger, ticket, response.status_code,
                     http.headers.get("request-id"), encoding in ("", "identity"))
    http.stream = _AsyncTap(inner, tap) if asynchronous else _SyncTap(inner, tap)


@cache
def _load_ledger(manifest_path: str) -> ValidationLedger:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    return ValidationLedger(manifest, list(get_config()[1].models.values()))


def validation_ledger() -> ValidationLedger | None:
    value = os.environ.get(ENVIRONMENT_VARIABLE)
    return _load_ledger(str(Path(value).resolve())) if value else None


class ValidationMiddleware(Middleware):
    def __init__(self, ledger: ValidationLedger) -> None:
        self.ledger = ledger

    def _ticket(self, request: Any) -> int | None:
        path = str(request.path).rstrip("/")
        if str(request.method).upper() != "POST":
            return None
        if path.endswith("/count_tokens"):
            self.ledger.count_operation()
            return None
        if not path.endswith("/messages"):
            raise BudgetExceeded("validation refuses an unbounded Claude operation")
        if request.retries_taken:
            raise BudgetExceeded("validation SDK retries must remain disabled")
        return self.ledger.reserve(_payload(request))

    def handle(self, request: Any, call_next: Any) -> Any:
        ticket = self._ticket(request)
        if ticket is None:
            return call_next(request)
        try:
            response = call_next(request)
        except BaseException:
            self.ledger.unknown(ticket, "transport exception")
            raise
        if request.stream or response.status_code >= 300:
            self.ledger.unknown(ticket, "stream or HTTP rejection", status=response.status_code)
            if request.stream and 200 <= response.status_code < 300:
                _tap_stream(self.ledger, ticket, response, asynchronous=False)
        else:
            self.ledger.reconcile(ticket, response.parse(), response.headers.get("request-id"))
        return response

    async def handle_async(self, request: Any, call_next: Any) -> Any:
        ticket = self._ticket(request)
        if ticket is None:
            return await call_next(request)
        try:
            response = await call_next(request)
        except BaseException:
            self.ledger.unknown(ticket, "transport exception")
            raise
        if request.stream or response.status_code >= 300:
            self.ledger.unknown(ticket, "stream or HTTP rejection", status=response.status_code)
            if request.stream and 200 <= response.status_code < 300:
                _tap_stream(self.ledger, ticket, response, asynchronous=True)
        else:
            self.ledger.reconcile(ticket, await response.parse(), response.headers.get("request-id"))
        return response


def validation_client_options(max_retries: int, kwargs: dict[str, Any]) -> int:
    ledger = validation_ledger()
    if ledger is None:
        return max_retries
    kwargs["middleware"] = [*(kwargs.get("middleware") or []), ValidationMiddleware(ledger)]
    return 0


def validation_raw_call(payload: dict[str, Any], call: Callable[[], _T]) -> _T:
    """Reserve raw Messages HTTP with the same allowance as shared SDK clients."""
    ledger = validation_ledger()
    if ledger is None:
        return call()
    ticket = ledger.reserve(payload)
    try:
        response = call()
    except BaseException:
        ledger.unknown(ticket, "raw transport exception")
        raise
    status = getattr(response, "status_code", 0)
    if 200 <= status < 300:
        ledger.reconcile(ticket, response.json(), response.headers.get("request-id"))  # type: ignore[attr-defined]
    else:
        ledger.unknown(ticket, "raw HTTP rejection", status=status)
    return response

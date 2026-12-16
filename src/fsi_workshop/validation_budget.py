"""Opt-in, per-process Claude reservations for a recorded validation attempt.

Set ``FSI_WORKSHOP_VALIDATION_BUDGET`` to a JSON manifest containing
``attempt_id``, ``max_usd``, ``max_requests``, ``max_input_tokens`` and an
absolute ``receipt_path``. Both shared client factories use the same ledger.
The receipt must be new: a second process cannot silently reset the allowance.
This covers direct Messages requests, including raw requests made through
``validation_raw_call``. Remote agent loops and CLI subprocesses need their own
reservation; this module does not claim to intercept them.

Text inputs reserve one token per serialized UTF-8 byte plus 1,024 framing
tokens. Unsupported media, server tools, compaction and hidden-history requests
are denied before transmission. Streams keep their full reservation; their
usage must be reconciled separately from the notebook's final-message receipt.
"""

from __future__ import annotations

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

from anthropic import Middleware

from fsi_workshop.budget import BudgetExceeded, estimate_usd
from fsi_workshop.config import ModelSpec, get_config

ENVIRONMENT_VARIABLE = "FSI_WORKSHOP_VALIDATION_BUDGET"
_T = TypeVar("_T")
_MODEL = re.compile(r"claude-(?:opus|sonnet|haiku)-(\d+)[.-](\d+)(?:\D|$)")
_HIDDEN = {"context_management", "task_budget", "container", "mcp_servers", "thread_id"}
_UNBOUNDED_TYPES = {"image", "image_url", "file", "base64", "url", "audio", "video"}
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


def _text_only(value: Any) -> None:
    if isinstance(value, dict):
        kind = value.get("type")
        if isinstance(kind, str) and kind in _UNBOUNDED_TYPES:
            raise BudgetExceeded("validation requires a separate bound for media or remote content")
        for child in value.values():
            _text_only(child)
    elif isinstance(value, list):
        for child in value:
            _text_only(child)


def _content_boundable(content: Any) -> None:
    if isinstance(content, str):
        return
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
            _content_boundable(block.get("content", ""))
            continue
        if kind == "document":
            source = block.get("source")
            if isinstance(source, dict):
                if source.get("type") == "text" and isinstance(source.get("data"), str):
                    continue
                if source.get("type") == "content":
                    _content_boundable(source.get("content"))
                    continue
        raise BudgetExceeded("validation needs a separate bound for this content block")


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
        self.holds: dict[int, tuple[ModelSpec, float]] = {}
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
        _content_boundable(body.get("system", ""))
        for message in body["messages"]:
            if not isinstance(message, dict):
                raise BudgetExceeded("validation requires explicit message objects")
            _content_boundable(message.get("content"))
        for tool in body.get("tools", []):
            if not isinstance(tool, dict) or tool.get("type", "custom") != "custom":
                raise BudgetExceeded("validation needs a separate reservation for server tools")
        _text_only(body)
        output_tokens = _positive_integer(body.get("max_tokens"), "max_tokens")
        try:
            encoded = json.dumps(body, ensure_ascii=False, allow_nan=False, sort_keys=True).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise BudgetExceeded("validation cannot bound this request body") from exc
        input_tokens = len(encoded) + 1024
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
            return estimate_usd(priced, 0 if cached else input_tokens, output_tokens,
                                input_tokens if cached else 0)
        model = max(candidates, key=projected)
        amount = projected(model)
        with self.lock:
            if self.requests >= self.max_requests or self.accounted_usd + amount > self.max_usd:
                self._write({"event": "denied", "reason": "aggregate ceiling",
                             "requests": self.requests, "accounted_usd": self.accounted_usd})
                raise BudgetExceeded("validation aggregate request or USD ceiling reached before send")
            self.requests += 1
            ticket = self.requests
            self.accounted_usd += amount
            self.holds[ticket] = model, amount
            if cached:
                self.cached_tickets.add(ticket)
            self._write({"event": "reserved", "ticket": ticket, "model": deployment,
                         "pricing_model": model.model_id, "model_version": model.model_version,
                         "input_bound": input_tokens, "max_tokens": output_tokens,
                         "reserved_usd": amount, "accounted_usd": self.accounted_usd,
                         "payload_sha256": hashlib.sha256(encoded).hexdigest()})
            return ticket

    def unknown(self, ticket: int, reason: str, *, status: int | None = None) -> None:
        with self.lock:
            self._write({"event": "unknown_reserved", "ticket": ticket, "reason": reason,
                         "http_status": status, "accounted_usd": self.accounted_usd})

    def count_operation(self) -> None:
        with self.lock:
            self._write({"event": "count_tokens", "inference": False})

    def reconcile(self, ticket: int, data: Any, request_id: str | None = None) -> None:
        if hasattr(data, "model_dump"):
            data = data.model_dump()
        usage = data.get("usage") if isinstance(data, dict) else None
        if not isinstance(usage, dict) or usage.get("iterations"):
            self.unknown(ticket, "missing or unsupported usage")
            return
        if ticket in self.cached_tickets and any(
            usage.get(key) is None for key in
            ("cache_creation_input_tokens", "cache_read_input_tokens")
        ):
            self.unknown(ticket, "cached request omitted cache usage")
            return
        try:
            values = {name: usage[name] for name in ("input_tokens", "output_tokens")}
            values.update({name: usage.get(name, 0) or 0 for name in
                           ("cache_creation_input_tokens", "cache_read_input_tokens")})
            if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in values.values()):
                raise ValueError("invalid usage")
        except (KeyError, ValueError):
            self.unknown(ticket, "missing or invalid usage")
            return
        with self.lock:
            model, hold = self.holds.pop(ticket)
            actual = estimate_usd(model, values["input_tokens"], values["output_tokens"],
                                  values["cache_creation_input_tokens"], values["cache_read_input_tokens"])
            # 1h cache writes expose a separate quantity on current API versions.
            creation = usage.get("cache_creation") or {}
            one_hour = creation.get("ephemeral_1h_input_tokens", 0) if isinstance(creation, dict) else 0
            if one_hour:
                # Keep the safe hold until a dedicated tier-aware receipt parser
                # can reconcile this less common pricing path.
                self.holds[ticket] = model, hold
                self.unknown(ticket, "one-hour cache receipt needs separate reconciliation")
                return
            self.accounted_usd += actual - hold
            self._write({"event": "completed", "ticket": ticket, "usage": values,
                         "estimated_usd": actual, "reserved_usd": hold,
                         "accounted_usd": self.accounted_usd, "request_id": request_id,
                         "response_id": data.get("id"), "model": data.get("model"),
                         "stop_reason": data.get("stop_reason")})
            if actual > hold or self.accounted_usd > self.max_usd:
                raise BudgetExceeded("observed usage exceeded its validation reservation; stop and reconcile")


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

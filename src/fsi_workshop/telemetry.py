"""Structured logging and optional OpenTelemetry export.

Kept deliberately thin. The workshop's telemetry lesson (roadmap module 19) is about what
to record for a Claude agent - tokens, cache hits, refusals, approvals, turn
counts - not about wiring an exporter. So this module gives labs a consistent
record shape and makes Azure Monitor export opt-in.

Redaction is not optional here. Prompts in these labs contain synthetic customer
records, and the habit of shipping raw prompts to a trace backend is exactly what
a bank's privacy review will reject.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any

from fsi_workshop.guardrails import is_refusal, redact_pii

_LOGGER_NAME = "fsi_workshop"


@dataclass
class CallRecord:
    """One Claude call, in the shape roadmap module 19 teaches you to dashboard."""

    lab: str
    role: str
    deployment: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    thinking_tokens: int = 0
    stop_reason: str = ""
    refused: bool = False
    latency_ms: float = 0.0
    usd: float = 0.0
    error_type: str = ""
    at: str = field(
        default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds")
    )

    @property
    def cache_hit(self) -> bool:
        return self.cache_read_tokens > 0

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def get_logger(name: str = _LOGGER_NAME) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(os.getenv("FSI_WORKSHOP_LOG_LEVEL", "INFO").upper())
    return logger


def log_event(event: str, /, **fields: Any) -> None:
    """Emit a structured event with PII-shaped values redacted."""
    safe = {k: redact_pii(str(v)) if isinstance(v, str) else v for k, v in fields.items()}
    get_logger().info("%s %s", event, json.dumps(safe, default=str, sort_keys=True))


def record_message(lab: str, role: str, deployment: str, message: Any,
                   latency_ms: float = 0.0, usd: float = 0.0) -> CallRecord:
    """Build a :class:`CallRecord` from an Anthropic ``Message``.

    Note ``refused``: a refusal is HTTP 200 with ``stop_reason='refusal'``.
    Recording it as a distinct outcome is the only way a dashboard shows it -
    otherwise refusals look like perfectly healthy successful traffic.
    """
    usage = getattr(message, "usage", None)

    def u(name: str) -> int:
        if usage is None:
            return 0
        value = usage.get(name) if isinstance(usage, dict) else getattr(usage, name, 0)
        return int(value or 0)

    details = getattr(usage, "output_tokens_details", None) if usage is not None else None
    thinking = 0
    if details is not None:
        thinking = int(
            (details.get("thinking_tokens") if isinstance(details, dict)
             else getattr(details, "thinking_tokens", 0)) or 0
        )

    return CallRecord(
        lab=lab,
        role=role,
        deployment=deployment,
        input_tokens=u("input_tokens"),
        output_tokens=u("output_tokens"),
        cache_read_tokens=u("cache_read_input_tokens"),
        cache_write_tokens=u("cache_creation_input_tokens"),
        thinking_tokens=thinking,
        stop_reason=str(getattr(message, "stop_reason", "") or ""),
        refused=is_refusal(message),
        latency_ms=latency_ms,
        usd=usd,
    )


def configure_azure_monitor_if_available(connection_string: str = "") -> bool:
    """Enable Azure Monitor export when the optional extra is installed.

    Returns True when tracing was configured. Never raises: telemetry must not
    be the reason a lab fails in front of a class.
    """
    conn = connection_string or os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "")
    if not conn:
        return False
    try:
        # The optional distro exports this at runtime but omits it from its stub.
        from azure.monitor.opentelemetry import configure_azure_monitor  # type: ignore[attr-defined]
    except ImportError:
        get_logger().warning(
            "APPLICATIONINSIGHTS_CONNECTION_STRING is set but the telemetry extra is "
            "not installed. Run: pip install -e \".[telemetry]\""
        )
        return False
    configure_azure_monitor(connection_string=conn)
    return True


@contextmanager
def timed() -> Iterator[dict[str, float]]:
    """Measure wall-clock latency for a call::

        with timed() as t:
            msg = client.messages.create(...)
        print(t["ms"])
    """
    import time

    holder: dict[str, float] = {"ms": 0.0}
    start = time.perf_counter()
    try:
        yield holder
    finally:
        holder["ms"] = (time.perf_counter() - start) * 1000.0

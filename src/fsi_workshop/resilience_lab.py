"""Offline quota planning and explicit retry/fallback decisions for notebook 61.

These helpers make no network calls or sleeps. The caller disables SDK retries
(``max_retries=0``), keeps one budget across every attempt, and records each
decision. Retrying a timeout can duplicate inference and its charge: use this
policy only for replay-safe generation, never for a payment or another side
effect. A monthly average from D08 is not evidence of available live quota.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Literal

RETRYABLE_STATUS_CODES = frozenset({408, 429, 500, 502, 503, 504})


def _finite_nonnegative(value: float, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite nonnegative number")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite nonnegative number")


def quota_plan(
    *,
    requests_per_minute: float,
    input_tokens_per_request: float,
    output_tokens_per_request: float,
    rpm: float | None,
    itpm: float | None,
    otpm: float | None,
) -> dict[str, object]:
    """Compare demand with three independent limits, retaining unknown limits.

    Supply the uncached input and bounded output estimate separately. Limits
    must come from the applicable deployment/service documentation, not D08's
    illustrative monthly history. This arithmetic does not model burst windows,
    concurrency or a service's token reservation algorithm.
    """
    for name, value in (
        ("requests_per_minute", requests_per_minute),
        ("input_tokens_per_request", input_tokens_per_request),
        ("output_tokens_per_request", output_tokens_per_request),
    ):
        _finite_nonnegative(value, name)
    limits = {"rpm": rpm, "itpm": itpm, "otpm": otpm}
    for name, limit in limits.items():
        if limit is not None:
            _finite_nonnegative(limit, name)
            if limit == 0:
                raise ValueError(f"{name} must be positive, or None when unknown")
    per_request = {"rpm": 1.0, "itpm": input_tokens_per_request,
                   "otpm": output_tokens_per_request}
    demand = {name: requests_per_minute * tokens for name, tokens in per_request.items()}
    if any(not math.isfinite(value) for value in demand.values()):
        raise ValueError("demand arithmetic overflowed")
    utilisation = {
        name: None if limit is None else demand[name] / limit
        for name, limit in limits.items()
    }
    known = {name: value for name, value in utilisation.items() if value is not None}
    unknown = [name for name, limit in limits.items() if limit is None]
    safe_rates = [
        limit / per_request[name] for name, limit in limits.items()
        if limit is not None and per_request[name] > 0
    ]
    return {
        "demand_per_minute": demand,
        "limits_per_minute": limits,
        "utilisation": utilisation,
        "binding_known_constraint": max(known, key=lambda name: known[name]) if known else None,
        "unknown_limits": unknown,
        "within_all_limits": (
            False if any(value > 1 for value in known.values()) else None if unknown else True
        ),
        "max_rpm_from_known_limits": min(safe_rates) if safe_rates else None,
    }


@dataclass(frozen=True)
class RetryDecision:
    retry: bool
    delay_seconds: float
    reason: str


@dataclass(frozen=True)
class RetryPolicy:
    """A bounded decision policy; attempt counts include the initial request.

    ``elapsed_wait`` is cumulative scheduled waiting, not request duration. Set
    an SDK request timeout separately. ``jitter`` is an injected value in [0, 1],
    permitting deterministic demonstrations without sleeping or inducing 429s.
    A server hint is a minimum: when it exceeds a limit, stop rather than retry
    earlier. An invalid retry header fails closed instead of hiding the error.
    """

    max_attempts: int = 3
    max_total_wait: float = 30.0
    base_delay: float = 1.0
    max_delay: float = 10.0

    def __post_init__(self) -> None:
        if isinstance(self.max_attempts, bool) or not isinstance(self.max_attempts, int):
            raise ValueError("max_attempts must be a positive integer")
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be a positive integer")
        for name in ("max_total_wait", "base_delay", "max_delay"):
            _finite_nonnegative(getattr(self, name), name)
        if self.base_delay > self.max_delay:
            raise ValueError("base_delay must not exceed max_delay")

    def decision(
        self,
        status_code: int,
        headers: Mapping[str, str],
        *,
        attempt: int,
        elapsed_wait: float,
        now: datetime,
        jitter: float = 0.5,
    ) -> RetryDecision:
        if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 1:
            raise ValueError("attempt must count the failed request, starting at 1")
        _finite_nonnegative(elapsed_wait, "elapsed_wait")
        _finite_nonnegative(jitter, "jitter")
        if jitter > 1:
            raise ValueError("jitter must be between 0 and 1")
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("now must be timezone-aware")
        if status_code not in RETRYABLE_STATUS_CODES:
            return RetryDecision(False, 0, "non_retryable_status")
        if attempt >= self.max_attempts:
            return RetryDecision(False, 0, "attempt_limit")
        try:
            hint = _retry_after_seconds(headers, now)
        except (ValueError, TypeError, OverflowError):
            return RetryDecision(False, 0, "invalid_retry_after")
        # Repeated doubling avoids overflow for a caller-supplied large attempt.
        exponential = self.base_delay
        for _ in range(min(attempt - 1, 1075)):
            exponential = min(self.max_delay, exponential * 2)
            if exponential >= self.max_delay:
                break
        delay = max(hint, exponential * (0.5 + 0.5 * jitter))
        if delay > self.max_delay:
            return RetryDecision(False, 0, "server_wait_exceeds_delay_limit")
        if elapsed_wait + delay > self.max_total_wait:
            return RetryDecision(False, 0, "wait_budget_exhausted")
        return RetryDecision(True, delay, "transient_status")


def _retry_after_seconds(headers: Mapping[str, str], now: datetime) -> float:
    """Use the greatest supplied minimum if multiple retry headers exist."""
    waits = [0.0]
    for key, raw in headers.items():
        if not isinstance(key, str) or not isinstance(raw, str):
            raise ValueError("retry headers must be strings")
        name = key.lower()
        if name not in {"retry-after", "retry-after-ms", "x-ms-retry-after-ms"}:
            continue
        value = raw.strip()
        try:
            delay = float(value)
        except ValueError:
            if name != "retry-after":
                raise ValueError("millisecond retry hint must be numeric") from None
            when = parsedate_to_datetime(value)
            if when.tzinfo is None:
                when = when.replace(tzinfo=UTC)
            delay = max(0.0, (when - now).total_seconds())
        else:
            _finite_nonnegative(delay, name)
            if name != "retry-after":
                delay /= 1000
        waits.append(delay)
    return max(waits)


@dataclass(frozen=True)
class Deployment:
    """Verified Claude deployment metadata, not inferred from its name.

    Version 1 is Anthropic-hosted; version 2 is Hosted on Azure. A Data Zone
    boundary must name the zone. ``auto``/router is allowed only as a version-1
    Global Standard route, never as a fallback for a zone-bound request.
    """

    name: str
    hosting_version: Literal["1", "2"]
    sku: Literal["GlobalStandard", "DataZoneStandard"]
    data_boundary: Literal["global", "us", "eu"]
    is_router: bool = False

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("deployment name is required")
        if self.hosting_version not in {"1", "2"}:
            raise ValueError("hosting_version must be verified as 1 or 2")
        if self.sku not in {"GlobalStandard", "DataZoneStandard"}:
            raise ValueError("unsupported deployment SKU")
        if self.data_boundary not in {"global", "us", "eu"}:
            raise ValueError("data_boundary must be global, us or eu")
        if self.sku == "GlobalStandard" and self.data_boundary != "global":
            raise ValueError("Global Standard cannot promise a Data Zone boundary")
        if self.sku == "DataZoneStandard":
            if self.hosting_version != "2" or self.data_boundary == "global":
                raise ValueError("Data Zone requires version 2 and an explicit zone")
        if self.is_router or self.name.casefold() == "auto":
            if self.hosting_version != "1" or self.sku != "GlobalStandard":
                raise ValueError("Claude router requires version-1 Global Standard")


def choose_fallback(
    primary: Deployment,
    candidates: Iterable[Deployment],
    *,
    approved: Iterable[str],
    required_boundary: Literal["global", "us", "eu"],
    status_code: int,
    attempts_exhausted: bool,
    request_replay_safe: bool,
) -> Deployment | None:
    """Pick the first approved, same-boundary fallback after transient failure.

    This selects a route; it does not send a second request or reserve budget.
    The caller must re-check its shared budget before sending. Authentication,
    validation and permission failures cannot trigger a backend change. Timeout
    replay may cost twice even for a side-effect-free prompt; keep that in the
    receipt. Metadata and the allowlist must be trusted configuration, not model
    output. A zone-bound workload stops when no same-zone candidate exists.
    """
    allowlist = frozenset(approved)
    if primary.name not in allowlist or primary.data_boundary != required_boundary:
        raise ValueError("primary must be approved for the required data boundary")
    if not attempts_exhausted or not request_replay_safe:
        return None
    if status_code not in RETRYABLE_STATUS_CODES:
        return None
    ordered = list(candidates)
    metadata = {primary.name: primary}
    for candidate in ordered:
        if candidate.name in metadata and candidate != metadata[candidate.name]:
            raise ValueError("conflicting metadata for one deployment name")
        metadata[candidate.name] = candidate
    return next((
        candidate for candidate in ordered
        if candidate.name != primary.name
        and candidate.name in allowlist
        and candidate.data_boundary == required_boundary
    ), None)

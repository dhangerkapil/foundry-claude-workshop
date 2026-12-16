"""Token, turn, and cost ceilings enforced before a request is sent.

Denial of wallet is a real risk in an agent workshop: a loop that re-reads a
document, a subagent that spawns subagents, a retry storm against a 40 RPM
deployment. The mitigation the plan requires is a numeric ceiling checked
*before* execution rather than a bill discovered afterwards.

``BudgetGuard`` is deliberately simple and in-process. It is a teaching device
and a blast-radius limiter for a classroom, not a billing system. Real spend
control belongs in an Azure budget with an action group, which
``docs/delivery/cost-model.md`` covers.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TypedDict

from fsi_workshop.config import ModelSpec


class BudgetExceeded(RuntimeError):
    """Raised before a request when it would breach a configured ceiling."""


@dataclass
class Usage:
    """Accumulated usage for one lab run."""

    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    requests: int = 0
    usd: float = 0.0

    def as_dict(self) -> dict[str, float | int]:
        return {
            "requests": self.requests,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cache_read_tokens": self.cache_read_tokens,
            "cache_write_tokens": self.cache_write_tokens,
            "usd": round(self.usd, 6),
        }


def estimate_usd(
    spec: ModelSpec,
    input_tokens: int,
    output_tokens: int,
    cache_write_tokens: int = 0,
    cache_read_tokens: int = 0,
) -> float:
    """Cost estimate in USD for one call.

    Prompt caching has three distinct rates, and collapsing them hides the
    lesson. A 5-minute cache *write* is billed above the base input rate
    (1.25x on the current Anthropic price list) while a cache *read* is billed
    far below it (0.1x on most models, 0.05x on Opus and Sonnet 5.5). So a cached prefix that is written and never read again
    costs more than not caching at all - which is exactly what happens when a
    prompt sits below the model's minimum cacheable length, or when changing
    ``output_config.effort`` invalidates the blocks.

    Falls back to the base input rate when cache rates are not configured, which
    over-estimates on a cache hit. For a classroom ceiling, over-estimating is
    the safe direction.

    Two price modifiers come from the model spec: a long-context tier (above
    ``long_context_threshold_tokens`` of prompt, the whole request is billed at
    the long-context rates; cache rates use their own long-context values or
    scale with the input rate) and a
    Data Zone uplift (``data_zone: true`` adds ``data_zone_uplift``, 10% by
    default, to the total).
    """
    input_rate = spec.input_cost_per_mtok
    output_rate = spec.output_cost_per_mtok
    write_rate = spec.cache_write_cost_per_mtok or input_rate
    read_rate = spec.cache_read_cost_per_mtok or input_rate
    prompt_tokens = input_tokens + cache_write_tokens + cache_read_tokens
    if (
        spec.long_context_threshold_tokens
        and prompt_tokens > spec.long_context_threshold_tokens
    ):
        # The tier reprices the whole request, not just the tokens above the line.
        # ModelSpec guarantees both rates exist whenever a threshold is set.
        scale = spec.long_context_input_cost_per_mtok / input_rate if input_rate else 1.0
        input_rate = spec.long_context_input_cost_per_mtok
        output_rate = spec.long_context_output_cost_per_mtok
        write_rate = spec.long_context_cache_write_cost_per_mtok or write_rate * scale
        read_rate = spec.long_context_cache_read_cost_per_mtok or read_rate * scale
    usd = (
        input_tokens / 1_000_000 * input_rate
        + output_tokens / 1_000_000 * output_rate
        + cache_write_tokens / 1_000_000 * write_rate
        + cache_read_tokens / 1_000_000 * read_rate
    )
    if spec.data_zone:
        usd *= 1 + spec.data_zone_uplift
    return usd


@dataclass
class BudgetGuard:
    """Enforce per-run ceilings on spend, requests, and turns."""

    max_usd: float = 0.50
    max_requests: int = 60
    max_turns: int = 12
    usage: Usage = field(default_factory=Usage)
    label: str = "lab"

    def check_before_request(self, spec: ModelSpec, projected_input: int,
                             projected_output: int) -> None:
        """Raise if the next call would breach a ceiling. Call before sending."""
        if self.usage.requests + 1 > self.max_requests:
            raise BudgetExceeded(
                f"[{self.label}] request ceiling reached: {self.max_requests} requests. "
                "Raise max_requests deliberately or investigate why the loop is not "
                "terminating."
            )
        projected = self.usage.usd + estimate_usd(spec, projected_input, projected_output)
        if projected > self.max_usd:
            raise BudgetExceeded(
                f"[{self.label}] cost ceiling reached: projected ${projected:.4f} "
                f"exceeds ${self.max_usd:.2f}. Spent so far ${self.usage.usd:.4f} over "
                f"{self.usage.requests} requests."
            )

    def check_turn(self, turn_index: int) -> None:
        if turn_index >= self.max_turns:
            raise BudgetExceeded(
                f"[{self.label}] turn ceiling reached: {self.max_turns} turns. "
                "An agent that will not stop is the failure being demonstrated."
            )

    def begin_request(self, spec: ModelSpec, projected_input: int, projected_output: int) -> None:
        """Check and count an attempt before dispatch, including rejected attempts.

        Pair with record_usage on success. A rejection still uses its request slot.
        """
        self.check_before_request(spec, projected_input, projected_output)
        self.usage.requests += 1

    def record(self, spec: ModelSpec, message_usage: object) -> Usage:
        """Count a completed request and its usage when begin_request was not used."""
        self.usage.requests += 1
        return self.record_usage(spec, message_usage)

    def record_usage(self, spec: ModelSpec, message_usage: object) -> Usage:
        """Record real usage from an Anthropic ``Message.usage`` object.

        Accepts the SDK object or any object exposing the same attributes, so a
        dict from a raw REST call works too.
        """
        get = _attr_getter(message_usage)
        in_tok = int(get("input_tokens", 0) or 0)
        out_tok = int(get("output_tokens", 0) or 0)
        cache_read = int(get("cache_read_input_tokens", 0) or 0)
        cache_write = int(get("cache_creation_input_tokens", 0) or 0)

        self.usage.input_tokens += in_tok
        self.usage.output_tokens += out_tok
        self.usage.cache_read_tokens += cache_read
        self.usage.cache_write_tokens += cache_write
        self.usage.usd += estimate_usd(spec, in_tok, out_tok, cache_write, cache_read)
        return self.usage

    def summary(self) -> str:
        u = self.usage
        cache_note = ""
        if u.cache_read_tokens or u.cache_write_tokens:
            cache_note = (
                f" | cache write {u.cache_write_tokens:,} read {u.cache_read_tokens:,}"
            )
        return (
            f"[{self.label}] {u.requests} request(s) | "
            f"in {u.input_tokens:,} out {u.output_tokens:,}{cache_note} | "
            f"~${u.usd:.4f} of ${self.max_usd:.2f} ceiling"
        )


@dataclass
class OtpmPacer:
    """Keep one process's ``max_tokens`` reservations inside a deployment's OTPM.

    Anthropic-style limiters reserve output tokens per minute from each
    request's ``max_tokens`` when it starts, so a cap above the deployment's
    OTPM can never be admitted, and two large caps sent inside one minute
    return 429. ``cap`` clamps a wanted ``max_tokens`` to the OTPM;
    ``wait_for`` sleeps until this process's reservations from the last
    ``window_s`` seconds leave room for the next one. It only sees this
    process's requests: other learners on the same deployment still count.
    """

    window_s: float = 60.0
    clock: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep
    _sent: dict[str, list[tuple[float, int]]] = field(default_factory=dict)

    @staticmethod
    def cap(spec: ModelSpec, wanted: int) -> int:
        """``wanted`` clamped to the spec's OTPM (unchanged when OTPM is unset)."""
        return min(wanted, spec.otpm) if spec.otpm else wanted

    def note(self, spec: ModelSpec, max_tokens: int) -> None:
        """Record a request already sent (for example outside the pacer)."""
        self._sent.setdefault(spec.deployment, []).append((self.clock(), max_tokens))

    def wait_for(self, spec: ModelSpec, max_tokens: int) -> float:
        """Sleep until ``max_tokens`` fits, record it, and return seconds waited."""
        waited = 0.0
        if spec.otpm:
            if max_tokens > spec.otpm:
                raise ValueError(
                    f"max_tokens={max_tokens} exceeds {spec.deployment}'s OTPM "
                    f"{spec.otpm}; clamp it with OtpmPacer.cap first"
                )
            sent = self._sent.setdefault(spec.deployment, [])
            while True:
                now = self.clock()
                sent[:] = [(t, n) for t, n in sent if now - t < self.window_s]
                if sum(n for _, n in sent) + max_tokens <= spec.otpm:
                    break
                delay = sent[0][0] + self.window_s - now + 0.5
                self.sleep(delay)
                waited += delay
        self.note(spec, max_tokens)
        return waited


def _attr_getter(obj: object):
    if isinstance(obj, dict):
        return lambda key, default=None: obj.get(key, default)
    return lambda key, default=None: getattr(obj, key, default)


class ClassLoad(TypedDict):
    """Demand and capacity values produced for one synchronised class minute."""

    class_size: int
    concurrent_requests: int
    tokens_per_minute_needed: int
    deployment_rpm: int
    deployment_tpm: int
    deployment_otpm: int
    rpm_utilisation: float
    tpm_utilisation: float
    binding_constraint: str


def projected_class_load(
    spec: ModelSpec,
    class_size: int,
    avg_tokens_per_request: int,
    synchronised_fraction: float,
) -> ClassLoad:
    """Project peak per-minute demand for a synchronised class moment.

    The dangerous moment in a live workshop is not average load, it is
    "everyone run this cell now". This models that minute against the
    deployment's observed RPM and uncached-input token limits. Claude OTPM is a
    separate published limit that the deployment API does not return; it is
    reported from ``otpm`` in the model spec when set, but not projected,
    because output length is set per lab by ``max_tokens``.
    """
    concurrent = max(1, round(class_size * synchronised_fraction))
    tokens_needed = concurrent * avg_tokens_per_request

    rpm_util = concurrent / spec.rpm if spec.rpm else float("inf")
    tpm_util = tokens_needed / spec.tpm if spec.tpm else float("inf")

    return {
        "class_size": class_size,
        "concurrent_requests": concurrent,
        "tokens_per_minute_needed": tokens_needed,
        "deployment_rpm": spec.rpm or 0,
        "deployment_tpm": spec.tpm or 0,
        "deployment_otpm": spec.otpm or 0,
        "rpm_utilisation": rpm_util,
        "tpm_utilisation": tpm_util,
        "binding_constraint": "rpm" if rpm_util >= tpm_util else "tpm",
    }

"""Helpers for notebook 37, long-running Claude (compaction, task budgets, threads, effort).

The notebook makes the API calls itself so learners see every request shape. This
module keeps the parts that are easy to get wrong and worth unit testing:

- building the long S04 credit-review context from the synthetic Meridian files;
- reading usage correctly when compaction runs, because the top-level ``usage`` of a
  compacted response covers only the final message iteration, and the summarising
  iteration is reported separately in ``usage.iterations`` (both are billed);
- pricing each compaction iteration on its own prompt size, so two sub-threshold
  passes never look like one long-context request;
- reserving a conservative cost for every iteration a request can bill before it
  is sent, holding it while the request is in flight, and replacing it with the
  exact billed cost afterwards (or keeping it when the outcome is ambiguous);
- counting and gating every HTTP attempt, including SDK retries and message-thread
  replays, with a client middleware, so no request reaches the service outside the
  guard's request ceiling;
- recognising only the feature-specific HTTP 400 a negative cell expects, and
  letting every other error (or an unexpected success) surface.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from anthropic import Middleware

from fsi_workshop.budget import BudgetExceeded, BudgetGuard, estimate_usd
from fsi_workshop.config import ModelSpec

REPO_ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC = REPO_ROOT / "data" / "synthetic"

BETA_COMPACTION = "compact-2026-01-12"
BETA_TASK_BUDGET = "task-budgets-2026-03-13"
BETA_THREADS = "message-threads-2026-08-12"
BETA_PER_MESSAGE_EFFORT = "mid-conversation-output-config-2026-07-01"

COMPACTION_MIN_TRIGGER = 50_000
TASK_BUDGET_MIN_TOTAL = 20_000
# Claude Haiku 5.5 bills prompts above this many tokens at its long-context rate.
LONG_CONTEXT_PRICE_LINE = 100_000
# Characters per token used to bound transcript text that was not counted. English
# prose averages about four; three over-estimates, which is the safe direction.
CHARS_PER_TOKEN_BOUND = 3
# Characters of D02 deposit-account JSON lines appended to the case file.
DEFAULT_LEDGER_CHARS = 120_000

_TEXT_SUFFIXES = {".md", ".txt", ".json", ".csv"}


def credit_case_documents(
    root: Path = SYNTHETIC, ledger_chars: int = DEFAULT_LEDGER_CHARS, *, classroom: bool = False,
) -> list[tuple[str, str]]:
    """Return ``(relative path, text)`` for the S04 case file, in a stable order.

    The 10-K risk-factor extract comes first, then the credit policies
    (``policy_corpus/POL-CRD-*``), every text file in the six synthetic loan
    packets, and a deposit-account extract from D02 (whole JSON lines, in file
    order, up to ``ledger_chars`` characters). Paths sort as POSIX strings, so the
    prompt prefix is identical across runs and platforms, which matters for caching
    and for comparing token counts. Answer keys are grading material and never
    enter the prompt.

    The extract exists to make the conversation long enough to reach the
    50,000-token compaction trigger while staying under the 100,000-token line
    above which Claude Haiku 5.5 bills at its long-context rate. On a small pool
    keep just the applications, tax returns and credit policy needed for DSCR.
    """
    docs: list[tuple[str, str]] = []
    if not classroom:
        risk = root / "meridian_10k_risk_factors.md"
        docs.append((risk.name, risk.read_text(encoding="utf-8")))
    found = {
        path.relative_to(root).as_posix(): path
        for base, pattern in (("policy_corpus", "POL-CRD-*"), ("loan_packets", "*"))
        for path in (root / base).rglob(pattern)
        if path.is_file() and path.suffix in _TEXT_SUFFIXES and "answer_key" not in path.name
    }
    if classroom:
        found = {name: path for name, path in found.items()
                 if path.name in {"credit_policy.md", "application.json"} or "business_tax_return" in path.name}
        ledger_chars = 0
    for name in sorted(found):
        docs.append((name, found[name].read_text(encoding="utf-8")))
    ledger = root / "accounts_transactions.jsonl"
    if ledger_chars > 0 and ledger.exists():
        lines: list[str] = []
        used = 0
        for line in ledger.read_text(encoding="utf-8").splitlines():
            if used + len(line) + 1 > ledger_chars:
                break
            lines.append(line)
            used += len(line) + 1
        docs.append((f"accounts_transactions.jsonl (first {len(lines)} accounts)", "\n".join(lines)))
    return docs


def credit_case_text(
    root: Path = SYNTHETIC, ledger_chars: int = DEFAULT_LEDGER_CHARS, *, classroom: bool = False,
) -> str:
    """The whole S04 case file as one delimited string (same arguments as ``credit_case_documents``)."""
    docs = credit_case_documents(root, ledger_chars, classroom=classroom)
    return "".join(f"\n\n===== {name} =====\n{text}" for name, text in docs).lstrip()


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


@dataclass(frozen=True)
class TurnUsage:
    """Billed tokens for one response, with compaction iterations included."""

    label: str
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    compaction_input_tokens: int
    compaction_output_tokens: int
    usd: float

    def as_row(self) -> dict[str, Any]:
        return {
            "turn": self.label,
            "input": self.input_tokens,
            "output": self.output_tokens,
            "cache_read": self.cache_read_tokens,
            "cache_write": self.cache_write_tokens,
            "compaction_in": self.compaction_input_tokens,
            "compaction_out": self.compaction_output_tokens,
            "usd": round(self.usd, 6),
        }


def turn_usage(label: str, usage: Any, spec: ModelSpec) -> TurnUsage:
    """Total billed usage for one response.

    When ``usage.iterations`` is present (compaction ran), each entry is billed and
    the top-level fields describe only the final ``message`` iteration, so the
    iterations are summed. Without iterations, the top-level fields are the bill.

    Each iteration is a separate prompt, so each is priced on its own size and the
    dollar amounts are summed. Pricing the summed tokens as one request would push
    two 74,000-token passes over a 100,000-token long-context line that neither
    crossed.
    """
    iterations = _get(usage, "iterations") or []
    rows = iterations if iterations else [usage]
    totals = {"in": 0, "out": 0, "read": 0, "write": 0, "c_in": 0, "c_out": 0}
    usd = 0.0
    for it in rows:
        i = int(_get(it, "input_tokens", 0) or 0)
        o = int(_get(it, "output_tokens", 0) or 0)
        read = int(_get(it, "cache_read_input_tokens", 0) or 0)
        write = int(_get(it, "cache_creation_input_tokens", 0) or 0)
        totals["in"] += i
        totals["out"] += o
        totals["read"] += read
        totals["write"] += write
        usd += estimate_usd(spec, i, o, write, read)
        if _get(it, "type") == "compaction":
            totals["c_in"] += i + read + write
            totals["c_out"] += o
    return TurnUsage(label, totals["in"], totals["out"], totals["read"], totals["write"],
                     totals["c_in"], totals["c_out"], usd)


def transcript_token_bound(messages: list[dict[str, Any]], first_message_tokens: int) -> int:
    """A conservative upper bound on the prompt tokens of ``messages``.

    The first message is the counted case file (``count_tokens`` is free and exact).
    Everything after it is bounded from its characters at
    ``CHARS_PER_TOKEN_BOUND`` characters per token, plus a per-message allowance,
    including thinking and compaction blocks kept in the transcript. This is a
    classroom estimate that errs high, not a tokenizer.
    """
    return first_message_tokens + _message_chars(messages[1:]) // CHARS_PER_TOKEN_BOUND + 50 * len(messages)


def _message_chars(messages: list[dict[str, Any]]) -> int:
    chars = 0
    for message in messages:
        content = message.get("content")
        if isinstance(content, str):
            chars += len(content)
            continue
        for block in content or []:
            for key in ("text", "thinking", "content"):
                value = _get(block, key)
                if isinstance(value, str):
                    chars += len(value)
    return chars


def text_token_bound(messages: list[dict[str, Any]], system: str = "") -> int:
    """A conservative upper bound on the prompt tokens of uncounted ``messages`` plus ``system``.

    Used for a message thread, whose full history the model reads (and a replay
    re-sends) even though a continue request carries only the new message.
    """
    return (_message_chars(messages) + len(system)) // CHARS_PER_TOKEN_BOUND + 50 * (len(messages) + 1)


def request_passes(prompt_tokens: int, max_tokens: int, compaction: bool) -> list[tuple[int, int]]:
    """The billed iterations one request can produce, as ``(input, output)`` pairs.

    With compaction on, the service can run a summarising pass over the whole
    prompt before the answering pass, and the probe saw both read the full file.
    The summarising pass is reserved at the request's ``max_tokens``, the only
    output cap the request enforces: the 2026-12-15 probes capped at 2,000 and
    1,500 saw summaries of exactly that length, so a smaller fixed reserve is
    not a safe upper bound.
    """
    passes = [(prompt_tokens, max_tokens)]
    if compaction:
        passes.insert(0, (prompt_tokens, max_tokens))
    return passes


@dataclass
class TurnPacer:
    """Pace one notebook kernel against both limits in the same rolling minute.

    Allow for a cold cache on every pass, even after a hit. OTPM uses the
    max_tokens of the request. Reserve both at the same instant so a wait for
    one limit cannot age out the other reservation before the request starts.
    """

    clock: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep
    _sent: dict[str, list[tuple[float, int, int]]] = field(default_factory=dict)

    def wait_for(self, spec: ModelSpec, passes: list[tuple[int, int]]) -> None:
        inputs = sum(i for i, _ in passes)
        output = max(o for _, o in passes)
        if not spec.tpm or inputs > spec.tpm:
            raise ValueError(f"One turn needs {inputs:,} input tokens. Check ITPM and reduce the case file.")
        if not spec.otpm or output > spec.otpm:
            raise ValueError(f"Check OTPM before requesting {output:,} output tokens.")
        sent = self._sent.setdefault(spec.deployment, [])
        while True:
            now = self.clock()
            sent[:] = [row for row in sent if now - row[0] < 60]
            if (sum(i for _, i, _ in sent) + inputs <= spec.tpm
                    and sum(o for _, _, o in sent) + output <= spec.otpm):
                sent.append((now, inputs, output))
                return
            delay = sent[0][0] + 60.5 - now
            print(f"Waiting {delay:.1f}s for this kernel's ITPM/OTPM window.", flush=True)
            self.sleep(delay)


def reserve(
    guard: BudgetGuard, spec: ModelSpec, passes: list[tuple[int, int]], *, cached_prefix: bool = False,
) -> float:
    """Raise ``BudgetExceeded`` unless every pass of the next request fits the ceiling.

    Each pass is priced on its own prompt size, like ``turn_usage``. Returns the
    reserved USD. ``guarded_call`` calls it before sending and holds the amount
    while the request is in flight; ``AttemptGate`` gates each HTTP attempt.
    """
    if guard.usage.requests + 1 > guard.max_requests:
        raise BudgetExceeded(
            f"[{guard.label}] request ceiling reached: {guard.max_requests} requests."
        )
    # An ephemeral cache write can cost more than ordinary input. Never budget
    # on a hit. Use the most expensive applicable rate for the whole prompt.
    reserved = sum(
        max(estimate_usd(spec, i, o), estimate_usd(spec, 0, o, cache_write_tokens=i),
            estimate_usd(spec, 0, o, cache_read_tokens=i))
        if cached_prefix else estimate_usd(spec, i, o)
        for i, o in passes
    )
    projected = guard.usage.usd + reserved
    if projected > guard.max_usd:
        raise BudgetExceeded(
            f"[{guard.label}] cost ceiling reached: projected ${projected:.4f} "
            f"exceeds ${guard.max_usd:.2f}. Spent so far ${guard.usage.usd:.4f} over "
            f"{guard.usage.requests} requests."
        )
    return reserved


def record_turn(guard: BudgetGuard, row: TurnUsage) -> None:
    """Record one sent request in the guard at its exact, per-iteration price.

    ``BudgetGuard.record`` would re-price the summed tokens as one prompt, the
    mistake ``turn_usage`` avoids. A refused request is recorded with zero usage
    so it still counts against the request ceiling.
    """
    guard.usage.requests += 1
    _add_usage(guard, row)


def _add_usage(guard: BudgetGuard, row: TurnUsage) -> None:
    u = guard.usage
    u.input_tokens += row.input_tokens
    u.output_tokens += row.output_tokens
    u.cache_read_tokens += row.cache_read_tokens
    u.cache_write_tokens += row.cache_write_tokens
    u.usd += row.usd


class AttemptGate(Middleware):
    """Client middleware that counts and gates every HTTP attempt to the Messages API.

    The SDK runs middleware once per HTTP attempt, inside its retry loop, so this
    sees what a per-call check cannot: automatic retries, and the full-history
    replay a message thread sends when the service has dropped the thread. Each
    attempt is checked against the request ceiling and counted *before* it is
    sent, so an attempt that then fails (any HTTP error, a timeout, an interrupted
    stream) still counts. ``count_tokens`` is free and is not counted. Install it
    with ``client.with_options(max_retries=0, middleware=[AttemptGate(guard)])``.
    """

    def __init__(self, guard: BudgetGuard) -> None:
        self.guard = guard
        self.attempts = 0

    def handle(self, request: Any, call_next: Any) -> Any:
        path = str(request.path).rstrip("/")
        if str(request.method).upper() == "POST" and path.endswith("/messages"):
            if self.guard.usage.requests + 1 > self.guard.max_requests:
                raise BudgetExceeded(
                    f"[{self.guard.label}] request ceiling reached: {self.guard.max_requests} "
                    "requests (an SDK retry or thread replay was stopped before sending)."
                )
            self.guard.usage.requests += 1
            self.attempts += 1
        return call_next(request)


def _rejected_before_inference(exc: BaseException) -> bool:
    status = getattr(exc, "status_code", None)
    return isinstance(exc, BudgetExceeded) or (isinstance(status, int) and 400 <= status < 500)


def guarded_call(
    guard: BudgetGuard,
    spec: ModelSpec,
    passes: list[tuple[int, int]],
    call: Callable[[], Any],
    label: str,
    ledger: list[dict[str, Any]] | None = None,
    *,
    pacer: TurnPacer | None = None,
    cached_prefix: bool = False,
) -> Any:
    """Send one request under ``guard``: reserve, hold, send, then reconcile.

    1. ``reserve`` checks the request ceiling and the worst-case cost of every pass.
    2. The reserved USD is held in the guard while the request is in flight, so a
       run interrupted mid-request still shows it as spent.
    3. On success the hold is replaced by the exact per-iteration cost of the
       reply, and its row is appended to ``ledger``.
    4. On an HTTP 4xx (the service rejected the request before inference) or a
       ``BudgetExceeded`` from ``AttemptGate`` the hold is released. Any other
       failure (5xx, timeout, connection drop, interrupt) keeps the hold, because
       the service may have billed work whose usage never reached us.

    Requests are counted per HTTP attempt by ``AttemptGate``. A call the gate did
    not see (a client without it, or a test double) still counts once, unless it
    was stopped by a ``BudgetExceeded`` before sending.
    """
    reserved = reserve(guard, spec, passes, cached_prefix=cached_prefix)
    if pacer is not None:
        pacer.wait_for(spec, passes)
    before = guard.usage.requests
    guard.usage.usd += reserved
    try:
        response = call()
    except BaseException as exc:
        if _rejected_before_inference(exc):
            guard.usage.usd -= reserved
        if guard.usage.requests == before and not isinstance(exc, BudgetExceeded):
            guard.usage.requests += 1
        raise
    guard.usage.usd -= reserved
    if guard.usage.requests == before:
        guard.usage.requests += 1
    row = turn_usage(label, _get(response, "usage") or {}, spec)
    _add_usage(guard, row)
    if ledger is not None:
        ledger.append(row.as_row())
    return response


def append_reply(messages: list[dict[str, Any]], reply: Any) -> None:
    """Append Claude's reply with its full content blocks.

    Appending only the text loses a ``compaction`` block, and the next request then
    resends the whole uncompacted history.
    """
    messages.append({"role": "assistant", "content": list(_get(reply, "content") or [])})


def reply_text(reply: Any) -> str:
    return "".join(_get(b, "text", "") or "" for b in (_get(reply, "content") or []) if _get(b, "type") == "text")


def has_compaction(reply: Any) -> bool:
    return any(_get(b, "type") == "compaction" for b in (_get(reply, "content") or []))


@dataclass(frozen=True)
class Rejection:
    """Outcome of a negative cell: whether the service refused, and what it said.

    ``response`` holds the reply when the service unexpectedly accepted the
    request, so its usage can still be recorded before the cell fails.
    """

    refused: bool
    status: int | None
    message: str
    response: Any = None


def expect_rejection(call: Callable[[], Any], expected: str) -> Rejection:
    """Run ``call`` and report the feature-specific HTTP 400 it should get.

    Only an HTTP 400 whose message contains ``expected`` (the field or error code
    the documentation names) counts as the refusal. Any other error, including an
    unrelated 400, 401, 403, 404, 422, 429 or 5xx, is re-raised: it says nothing
    about the feature. A success is returned as ``refused=False`` with the
    response, so the notebook can record its usage and then fail the check.
    """
    try:
        response = call()
    except Exception as exc:  # noqa: BLE001 - classified below
        message = str(exc)
        if getattr(exc, "status_code", None) == 400 and expected in message:
            return Rejection(True, 400, message[:400])
        raise
    return Rejection(False, None, "accepted", response)

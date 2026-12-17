from types import SimpleNamespace

import pytest

from fsi_workshop.budget import BudgetExceeded, BudgetGuard, estimate_usd
from fsi_workshop.config import ModelSpec
from fsi_workshop.long_running import (
    AttemptGate,
    TurnPacer,
    append_reply,
    credit_case_documents,
    credit_case_text,
    expect_rejection,
    guarded_call,
    has_compaction,
    record_turn,
    reply_text,
    request_passes,
    reserve,
    text_token_bound,
    transcript_token_bound,
    turn_usage,
)


def haiku_spec() -> ModelSpec:
    return ModelSpec(
        deployment="h",
        model_id="claude-haiku-5-5",
        input_cost_per_mtok=0.10,
        output_cost_per_mtok=0.50,
    )


def haiku_long_context_spec() -> ModelSpec:
    # The example config's small role: list prices up to 100K prompt tokens, 5x above.
    return ModelSpec(
        deployment="h",
        model_id="claude-haiku-5-5",
        input_cost_per_mtok=0.10,
        output_cost_per_mtok=0.50,
        long_context_threshold_tokens=100_000,
        long_context_input_cost_per_mtok=0.50,
        long_context_output_cost_per_mtok=2.50,
    )


def test_case_file_is_synthetic_ordered_and_large_enough_to_compact() -> None:
    docs = credit_case_documents()
    names = [name for name, _ in docs]
    assert names[0] == "meridian_10k_risk_factors.md"
    files = names[1:-1]
    assert files == sorted(files)
    assert all(name.startswith(("loan_packets/", "policy_corpus/POL-CRD-")) for name in files)
    assert names[-1].startswith("accounts_transactions.jsonl (first ")
    assert not any("answer_key" in name for name in names), "grading keys must never reach the prompt"
    assert "loan_packets/credit_policy.md" in names
    text = credit_case_text()
    assert text.startswith("===== meridian_10k_risk_factors.md =====")
    assert "SYNTHETIC" in text
    # The live notebook checks the token window with count_tokens; offline, check size and bounds.
    assert 140_000 < len(text) < 230_000
    assert len(docs[-1][1]) <= 120_000
    assert credit_case_documents(ledger_chars=0)[-1][0] != docs[-1][0]


def test_turn_usage_without_iterations_uses_top_level() -> None:
    usage = SimpleNamespace(input_tokens=1_000, output_tokens=200, cache_read_input_tokens=0,
                            cache_creation_input_tokens=0, iterations=None)
    row = turn_usage("t1", usage, haiku_spec())
    assert (row.input_tokens, row.output_tokens, row.compaction_input_tokens) == (1_000, 200, 0)
    assert row.usd == pytest.approx(1_000 / 1e6 * 0.10 + 200 / 1e6 * 0.50)


def test_classroom_case_keeps_the_six_applications_and_policy_without_bulk_ledger():
    docs = credit_case_documents(classroom=True)
    assert sum(name.endswith("/application.json") for name, _ in docs) == 6
    text = credit_case_text(classroom=True)
    assert "credit_policy.md" in text and "business_tax_return" in text
    assert "accounts_transactions" not in text and "answer_key" not in text
    assert len(text.encode()) < 25_000


def test_pacer_accounts_for_both_passes_and_output_in_the_same_rolling_minute():
    now = [0.0]
    pacer = TurnPacer(clock=lambda: now[0], sleep=lambda delay: now.__setitem__(0, now[0] + delay))
    spec = haiku_spec().model_copy(update={"tpm": 50_000, "otpm": 8_000})
    pacer.wait_for(spec, [(20_000, 100)])
    now[0] = 10
    pacer.wait_for(spec, [(30_000, 100)])
    pacer.wait_for(spec, [(12_000, 500), (12_000, 500)])
    assert now[0] == 70.5
    pacer.wait_for(spec, [(500, 8_000)])
    assert now[0] == 131
    with pytest.raises(ValueError, match="ITPM"):
        pacer.wait_for(spec, [(25_001, 50)] * 2)
    with pytest.raises(ValueError, match="OTPM"):
        pacer.wait_for(spec, [(1, 8_001)])
    assert now[0] == 131


def test_cold_cache_writes_are_reserved_and_cached_compaction_is_visible():
    spec = haiku_spec().model_copy(update={"cache_write_cost_per_mtok": 0.125})
    guard = BudgetGuard(max_usd=0.0011)
    with pytest.raises(BudgetExceeded):
        guarded_call(guard, spec, [(10_000, 10)], lambda: pytest.fail("over budget"),
                     "cold", cached_prefix=True)
    row = turn_usage("compaction", {"iterations": [
        {"type": "compaction", "input_tokens": 20, "cache_read_input_tokens": 50_000,
         "cache_creation_input_tokens": 100},
    ]}, spec)
    assert row.compaction_input_tokens == 50_120
    assert (row.input_tokens, row.cache_read_tokens, row.cache_write_tokens) == (20, 50_000, 100)


def test_turn_usage_sums_compaction_iterations() -> None:
    usage = {
        "input_tokens": 3_000,
        "output_tokens": 150,
        "iterations": [
            {"type": "compaction", "input_tokens": 60_000, "output_tokens": 1_800},
            {"type": "message", "input_tokens": 3_000, "output_tokens": 150},
        ],
    }
    row = turn_usage("compacted", usage, haiku_spec())
    assert row.input_tokens == 63_000
    assert row.output_tokens == 1_950
    assert row.compaction_input_tokens == 60_000
    assert row.compaction_output_tokens == 1_800
    assert row.as_row()["usd"] == pytest.approx(63_000 / 1e6 * 0.10 + 1_950 / 1e6 * 0.50)


def test_append_reply_keeps_compaction_block() -> None:
    reply = SimpleNamespace(content=[SimpleNamespace(type="compaction", content="summary"),
                                     SimpleNamespace(type="text", text="DSCR 1.08x")])
    messages: list[dict] = []
    append_reply(messages, reply)
    assert messages[0]["role"] == "assistant"
    assert [b.type for b in messages[0]["content"]] == ["compaction", "text"]
    assert has_compaction(reply)
    assert reply_text(reply) == "DSCR 1.08x"


class _Err(Exception):
    def __init__(self, status: int, message: str = "") -> None:
        super().__init__(f"Error code: {status} - {message}")
        self.status_code = status


def test_expect_rejection_accepts_only_the_expected_400() -> None:
    def call():
        raise _Err(400, "context_management.edits.0.compact_20260112: trigger.value must be at least 50000")
    got = expect_rejection(call, "trigger.value must be at least 50000")
    assert got.refused and got.status == 400


def test_expect_rejection_returns_unexpected_success_with_response() -> None:
    reply = SimpleNamespace(usage={"input_tokens": 20, "output_tokens": 5})
    got = expect_rejection(lambda: reply, "anything")
    assert got.refused is False and got.response is reply


def test_expect_rejection_reraises_unrelated_400() -> None:
    def call():
        raise _Err(400, "messages: field required")
    with pytest.raises(_Err):
        expect_rejection(call, "thread_unsupported_request")


@pytest.mark.parametrize("status", [401, 403, 404, 422, 429, 500])
def test_expect_rejection_reraises_other_statuses(status: int) -> None:
    def call():
        raise _Err(status, "thread_unsupported_request")
    with pytest.raises(_Err):
        expect_rejection(call, "thread_unsupported_request")


def test_expect_rejection_reraises_non_http_errors() -> None:
    with pytest.raises(ValueError):
        expect_rejection(lambda: (_ for _ in ()).throw(ValueError("bug")), "x")


def test_compaction_iterations_are_priced_separately() -> None:
    # The 2026-12-15 probe: two passes under 100K each, 147,380 tokens in total.
    usage = {
        "input_tokens": 73_668,
        "output_tokens": 1_256,
        "iterations": [
            {"type": "compaction", "input_tokens": 73_712, "output_tokens": 2_000},
            {"type": "message", "input_tokens": 73_668, "output_tokens": 1_256},
        ],
    }
    row = turn_usage("compacted", usage, haiku_long_context_spec())
    expected = (73_712 + 73_668) / 1e6 * 0.10 + (2_000 + 1_256) / 1e6 * 0.50
    assert row.input_tokens == 147_380
    assert row.usd == pytest.approx(expected)
    assert row.usd == pytest.approx(0.016366, abs=1e-6)


def test_record_turn_keeps_exact_cost_and_counts_requests() -> None:
    guard = BudgetGuard(max_usd=0.20, max_requests=20)
    usage = {"iterations": [{"type": "compaction", "input_tokens": 73_712, "output_tokens": 2_000},
                            {"type": "message", "input_tokens": 73_668, "output_tokens": 1_256}]}
    row = turn_usage("c", usage, haiku_long_context_spec())
    record_turn(guard, row)
    record_turn(guard, turn_usage("refused", {"input_tokens": 0, "output_tokens": 0}, haiku_spec()))
    assert guard.usage.requests == 2
    assert guard.usage.usd == pytest.approx(row.usd)
    assert guard.usage.input_tokens == 147_380


def test_reserve_covers_every_compaction_pass() -> None:
    spec = haiku_long_context_spec()
    passes = request_passes(73_572, 800, compaction=True)
    assert passes == [(73_572, 800), (73_572, 800)]
    assert request_passes(73_572, 800, compaction=False) == [(73_572, 800)]
    guard = BudgetGuard(max_usd=0.20, max_requests=20)
    guard.usage.usd = 0.19
    # A single-pass projection would fit; two passes of the full file do not.
    with pytest.raises(BudgetExceeded):
        reserve(guard, spec, passes)
    guard.usage.usd = 0.0
    assert reserve(guard, spec, passes) == pytest.approx(
        2 * 73_572 / 1e6 * 0.10 + (800 + 800) / 1e6 * 0.50)


def test_reserve_memo_near_ceiling_covers_full_summary_pass() -> None:
    """F172: an 8,000-token memo near the ceiling must reserve the summary at max_tokens.

    With USD 0.179 spent, two passes of 73,500 input tokens and up to 8,000 output
    tokens each would reconcile to about USD 0.2017; the reservation must refuse it.
    """
    spec = haiku_long_context_spec()
    passes = request_passes(73_500, 8_000, compaction=True)
    assert passes == [(73_500, 8_000), (73_500, 8_000)]
    worst = 2 * 73_500 / 1e6 * 0.10 + 2 * 8_000 / 1e6 * 0.50
    guard = BudgetGuard(max_usd=0.20, max_requests=20)
    guard.usage.usd = 0.179
    assert 0.179 + worst > 0.20
    with pytest.raises(BudgetExceeded):
        reserve(guard, spec, passes)
    assert guard.usage.usd == pytest.approx(0.179)
    guard.usage.usd = 0.0
    assert reserve(guard, spec, passes) == pytest.approx(worst)


def test_reserve_enforces_request_ceiling() -> None:
    guard = BudgetGuard(max_usd=1.0, max_requests=0)
    with pytest.raises(BudgetExceeded):
        reserve(guard, haiku_spec(), [(10, 10)])


def test_transcript_bound_counts_later_blocks_conservatively() -> None:
    messages = [
        {"role": "user", "content": "case file"},
        {"role": "assistant", "content": [SimpleNamespace(type="compaction", content="s" * 3_000),
                                           SimpleNamespace(type="thinking", thinking="t" * 300),
                                           SimpleNamespace(type="text", text="x" * 300)]},
        {"role": "user", "content": "q" * 30},
    ]
    assert transcript_token_bound(messages, 70_000) == 70_000 + 3_630 // 3 + 150


def test_credit_case_text_forwards_ledger_chars() -> None:
    full = credit_case_text()
    without = credit_case_text(ledger_chars=0)
    assert len(without) < len(full)
    assert "accounts_transactions.jsonl" not in without
    assert without == "".join(
        f"\n\n===== {n} =====\n{t}" for n, t in credit_case_documents(ledger_chars=0)
    ).lstrip()


def test_text_token_bound_includes_system_and_every_message() -> None:
    messages = [{"role": "user", "content": "q" * 300},
                {"role": "assistant", "content": [SimpleNamespace(type="text", text="a" * 300)]}]
    assert text_token_bound(messages, "s" * 300) == 900 // 3 + 50 * 3


class _Gate:
    """Drives AttemptGate the way the SDK does: once per HTTP attempt."""

    def __init__(self, gate: AttemptGate) -> None:
        self.gate = gate
        self.sent = 0

    def attempt(self, path: str = "/anthropic/v1/messages", status: int | None = None) -> str:
        def call_next(_request):
            self.sent += 1
            if status is not None:
                raise _Err(status, "boom")
            return "ok"
        return self.gate.handle(SimpleNamespace(method="post", path=path), call_next)


def test_guarded_call_counts_failed_attempts_against_the_request_ceiling() -> None:
    # Codex's reproduction: a create that always returns HTTP 400 must not exceed 20 sends.
    guard = BudgetGuard(max_usd=0.20, max_requests=20)
    driver = _Gate(AttemptGate(guard))
    for _ in range(25):
        try:
            guarded_call(guard, haiku_spec(), [(1_000, 50)], lambda: driver.attempt(status=400), "x")
        except (_Err, BudgetExceeded):
            pass
    assert driver.sent == 20
    assert guard.usage.requests == 20
    assert guard.usage.usd == pytest.approx(0.0)  # 4xx: rejected before inference, hold released


def test_guarded_call_counts_once_without_the_gate() -> None:
    guard = BudgetGuard(max_usd=0.20, max_requests=2)
    for _ in range(2):
        with pytest.raises(_Err):
            guarded_call(guard, haiku_spec(), [(10, 10)], lambda: (_ for _ in ()).throw(_Err(400)), "x")
    with pytest.raises(BudgetExceeded):
        guarded_call(guard, haiku_spec(), [(10, 10)], lambda: None, "x")
    assert guard.usage.requests == 2


@pytest.mark.parametrize("exc", [_Err(500, "overloaded"), TimeoutError("read timeout"), KeyboardInterrupt()])
def test_guarded_call_keeps_the_hold_when_the_outcome_is_ambiguous(exc: BaseException) -> None:
    guard = BudgetGuard(max_usd=0.20, max_requests=20)
    passes = request_passes(70_000, 800, compaction=True)

    def call():
        raise exc
    with pytest.raises(type(exc)):
        guarded_call(guard, haiku_spec(), passes, call, "x")
    assert guard.usage.requests == 1
    assert guard.usage.usd == pytest.approx(sum(estimate_usd(haiku_spec(), i, o) for i, o in passes))


def test_guarded_call_replaces_the_hold_with_the_exact_cost() -> None:
    guard = BudgetGuard(max_usd=0.20, max_requests=20)
    ledger: list[dict] = []
    reply = SimpleNamespace(usage={"input_tokens": 1_000, "output_tokens": 100})
    got = guarded_call(guard, haiku_spec(), [(70_000, 800)], lambda: reply, "turn", ledger)
    assert got is reply
    assert guard.usage.requests == 1
    assert guard.usage.usd == pytest.approx(1_000 / 1e6 * 0.10 + 100 / 1e6 * 0.50)
    assert ledger[-1]["turn"] == "turn" and ledger[-1]["input"] == 1_000


def test_attempt_gate_counts_thread_replays_and_skips_count_tokens() -> None:
    guard = BudgetGuard(max_usd=0.20, max_requests=3)
    gate = AttemptGate(guard)
    driver = _Gate(gate)
    reply = SimpleNamespace(usage={"input_tokens": 10, "output_tokens": 5})

    def thread_send_with_replay():
        # The SDK thread loop: thread_not_found on continue, then a full-history replay.
        with pytest.raises(_Err):
            driver.attempt(status=404)
        driver.attempt()
        return reply

    driver.attempt(path="/anthropic/v1/messages/count_tokens")
    guarded_call(guard, haiku_spec(), [(100, 50)], thread_send_with_replay, "thread")
    assert gate.attempts == 2 and guard.usage.requests == 2
    # One request left: a send that needs a replay is stopped before its second attempt.
    with pytest.raises(BudgetExceeded):
        guarded_call(guard, haiku_spec(), [(100, 50)], thread_send_with_replay, "thread")
    assert driver.sent == 4  # count_tokens + 2 + 1; the blocked replay was never sent
    assert guard.usage.requests == 3


def test_negative_cell_pattern_records_refusals_and_accepted_successes() -> None:
    guard = BudgetGuard(max_usd=0.20, max_requests=20)
    ledger: list[dict] = []

    def refused():
        raise _Err(400, "trigger.value must be at least 50000")
    got = expect_rejection(
        lambda: guarded_call(guard, haiku_spec(), request_passes(500, 50, True), refused, "neg", ledger),
        "trigger.value must be at least 50000")
    assert got.refused and guard.usage.requests == 1 and guard.usage.usd == pytest.approx(0.0)
    reply = SimpleNamespace(usage={"input_tokens": 20, "output_tokens": 5})
    got = expect_rejection(
        lambda: guarded_call(guard, haiku_spec(), request_passes(500, 50, True), lambda: reply, "neg2", ledger),
        "anything")
    assert not got.refused and guard.usage.requests == 2 and ledger[-1]["turn"] == "neg2"

from types import SimpleNamespace

import pytest

from fsi_workshop.budget import (
    BudgetExceeded,
    BudgetGuard,
    Usage,
    estimate_usd,
    projected_class_load,
)
from fsi_workshop.config import ModelSpec


def sonnet_spec() -> ModelSpec:
    return ModelSpec(
        deployment="claude-sonnet-5-5",
        model_id="claude-sonnet-5-5",
        rpm=20,
        tpm=20_000,
        input_cost_per_mtok=2.00,
        output_cost_per_mtok=10.00,
        cache_write_cost_per_mtok=2.50,
        cache_read_cost_per_mtok=0.20,
    )


def test_estimate_usd_uses_distinct_cache_rates() -> None:
    spec = sonnet_spec()

    cost = estimate_usd(
        spec,
        input_tokens=1_000_000,
        output_tokens=1_000_000,
        cache_write_tokens=1_000_000,
        cache_read_tokens=1_000_000,
    )

    assert cost == pytest.approx(14.70)
    assert cost != pytest.approx(16.00)


def test_budget_guard_refuses_usd_ceiling_breach() -> None:
    guard = BudgetGuard(max_usd=0.001, max_requests=10, usage=Usage(), label="test")

    with pytest.raises(BudgetExceeded, match="cost ceiling"):
        guard.check_before_request(sonnet_spec(), projected_input=1_000_000, projected_output=0)


def test_budget_guard_refuses_request_count_ceiling_breach() -> None:
    guard = BudgetGuard(max_usd=1.0, max_requests=1, usage=Usage(requests=1), label="test")

    with pytest.raises(BudgetExceeded, match="request ceiling"):
        guard.check_before_request(sonnet_spec(), projected_input=1, projected_output=1)


def test_budget_guard_record_counts_cache_tokens_at_cache_rates() -> None:
    guard = BudgetGuard(max_usd=1.0, usage=Usage(), label="test")
    usage = SimpleNamespace(
        input_tokens=100,
        output_tokens=200,
        cache_creation_input_tokens=300,
        cache_read_input_tokens=400,
    )

    recorded = guard.record(sonnet_spec(), usage)

    assert recorded.requests == 1
    assert recorded.cache_write_tokens == 300
    assert recorded.cache_read_tokens == 400
    assert recorded.usd == pytest.approx(estimate_usd(sonnet_spec(), 100, 200, 300, 400))


def test_projected_class_load_identifies_itpm_binding_constraint() -> None:
    load = projected_class_load(
        sonnet_spec(),
        class_size=12,
        avg_tokens_per_request=2_500,
        synchronised_fraction=0.8,
    )

    assert load["concurrent_requests"] == 10
    assert load["tokens_per_minute_needed"] == 25_000
    assert load["rpm_utilisation"] == pytest.approx(0.5)
    assert load["tpm_utilisation"] == pytest.approx(1.25)
    assert load["binding_constraint"] == "tpm"


def test_projected_class_load_identifies_class_that_fits() -> None:
    load = projected_class_load(
        sonnet_spec(),
        class_size=6,
        avg_tokens_per_request=2_500,
        synchronised_fraction=0.8,
    )

    assert load["concurrent_requests"] == 5
    assert load["rpm_utilisation"] < 0.75
    assert load["tpm_utilisation"] < 0.75
    assert load["binding_constraint"] == "tpm"


def test_projected_class_load_identifies_rpm_binding_constraint() -> None:
    load = projected_class_load(
        sonnet_spec(),
        class_size=25,
        avg_tokens_per_request=100,
        synchronised_fraction=1.0,
    )

    assert load["concurrent_requests"] == 25
    assert load["rpm_utilisation"] == pytest.approx(1.25)
    assert load["tpm_utilisation"] == pytest.approx(0.125)
    assert load["binding_constraint"] == "rpm"


class _FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0
        self.slept: list[float] = []

    def time(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


def _otpm_spec(otpm: int | None = 8000) -> ModelSpec:
    return ModelSpec(deployment="claude-haiku-5-5", model_id="claude-haiku-5-5", otpm=otpm)


def test_otpm_pacer_clamps_cap_to_otpm() -> None:
    from fsi_workshop.budget import OtpmPacer

    assert OtpmPacer.cap(_otpm_spec(), 16_000) == 8000
    assert OtpmPacer.cap(_otpm_spec(), 2000) == 2000
    assert OtpmPacer.cap(_otpm_spec(None), 16_000) == 16_000


def test_otpm_pacer_waits_until_window_has_room() -> None:
    from fsi_workshop.budget import OtpmPacer

    fake = _FakeClock()
    pacer = OtpmPacer(clock=fake.time, sleep=fake.sleep)
    spec = _otpm_spec()
    assert pacer.wait_for(spec, 2000) == 0
    fake.now += 10
    waited = pacer.wait_for(spec, 8000)  # 2000 + 8000 > 8000: wait for the first to expire
    assert waited == pytest.approx(50.5)
    assert pacer.wait_for(_otpm_spec(), 0) == 0
    fake.now += 5
    assert pacer.wait_for(spec, 8000) == pytest.approx(60.5 - 5)


def test_otpm_pacer_tracks_deployments_separately_and_rejects_oversize() -> None:
    from fsi_workshop.budget import OtpmPacer

    fake = _FakeClock()
    pacer = OtpmPacer(clock=fake.time, sleep=fake.sleep)
    pacer.wait_for(_otpm_spec(), 8000)
    other = ModelSpec(deployment="claude-sonnet-5-5", otpm=8000)
    assert pacer.wait_for(other, 1500) == 0
    with pytest.raises(ValueError, match="OTPM"):
        pacer.wait_for(_otpm_spec(), 9000)

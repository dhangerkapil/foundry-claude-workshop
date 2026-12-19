"""Safety invariants for the offline quota and resilience exercise."""

from datetime import UTC, datetime

import pytest

from fsi_workshop.resilience_lab import Deployment, RetryPolicy, choose_fallback, quota_plan

NOW = datetime(2026, 12, 15, 9, 0, tzinfo=UTC)


def test_output_quota_binds_even_with_spare_input_quota():
    result = quota_plan(requests_per_minute=20, input_tokens_per_request=1000,
                        output_tokens_per_request=500, rpm=40, itpm=100000, otpm=5000)
    assert result["demand_per_minute"] == {"rpm": 20, "itpm": 20000, "otpm": 10000}
    assert result["utilisation"] == {"rpm": 0.5, "itpm": 0.2, "otpm": 2}
    assert result["binding_known_constraint"] == "otpm"
    assert result["max_rpm_from_known_limits"] == 10
    assert result["within_all_limits"] is False


def test_unknown_output_quota_is_not_an_admission_success():
    result = quota_plan(requests_per_minute=1, input_tokens_per_request=100,
                        output_tokens_per_request=10, rpm=40, itpm=100000, otpm=None)
    assert result["unknown_limits"] == ["otpm"]
    assert result["within_all_limits"] is None
    assert result["utilisation"]["otpm"] is None


def test_known_overload_still_fails_when_another_limit_is_unknown():
    result = quota_plan(requests_per_minute=50, input_tokens_per_request=100,
                        output_tokens_per_request=10, rpm=40, itpm=100000, otpm=None)
    assert result["within_all_limits"] is False


@pytest.mark.parametrize("bad", [-1, float("nan"), float("inf"), True])
def test_invalid_demand_is_rejected(bad):
    with pytest.raises(ValueError):
        quota_plan(requests_per_minute=bad, input_tokens_per_request=1,
                   output_tokens_per_request=1, rpm=1, itpm=1, otpm=1)


@pytest.mark.parametrize("headers,minimum", [
    ({"Retry-After": "3"}, 3),
    ({"retry-after-ms": "2500"}, 2.5),
    ({"x-ms-retry-after-ms": "2100"}, 2.1),
    ({"Retry-After": "Tue, 15 Dec 2026 09:00:04 GMT"}, 4),
    ({"Retry-After": "2", "retry-after-ms": "3000"}, 3),
])
def test_retry_never_runs_before_server_hint(headers, minimum):
    result = RetryPolicy().decision(429, headers, attempt=1, elapsed_wait=0, now=NOW)
    assert result.retry
    assert result.delay_seconds >= minimum


@pytest.mark.parametrize("bad", ["garbage", "-1", "nan", "inf", "", None])
def test_invalid_retry_hint_fails_closed(bad):
    result = RetryPolicy().decision(429, {"Retry-After": bad}, attempt=1,
                                    elapsed_wait=0, now=NOW)
    assert not result.retry
    assert result.reason == "invalid_retry_after"


def test_long_server_hint_is_not_clipped_into_an_early_retry():
    result = RetryPolicy().decision(429, {"Retry-After": "120"}, attempt=1,
                                    elapsed_wait=0, now=NOW)
    assert not result.retry
    assert result.reason == "server_wait_exceeds_delay_limit"


def test_attempt_limit_counts_initial_request():
    policy = RetryPolicy(max_attempts=2)
    assert policy.decision(503, {}, attempt=1, elapsed_wait=0, now=NOW).retry
    result = policy.decision(503, {}, attempt=2, elapsed_wait=1, now=NOW)
    assert not result.retry
    assert result.reason == "attempt_limit"


def test_wait_budget_is_shared_across_attempts():
    policy = RetryPolicy(max_attempts=10, max_total_wait=2)
    first = policy.decision(429, {}, attempt=1, elapsed_wait=0, now=NOW, jitter=1)
    second = policy.decision(429, {}, attempt=2, elapsed_wait=first.delay_seconds,
                             now=NOW, jitter=1)
    assert first.delay_seconds == 1
    assert not second.retry
    assert second.reason == "wait_budget_exhausted"


@pytest.mark.parametrize("status", [200, 400, 401, 403, 404, 409, 501])
def test_terminal_status_never_retries(status):
    assert not RetryPolicy().decision(status, {}, attempt=1, elapsed_wait=0, now=NOW).retry


@pytest.mark.parametrize("status", [408, 429, 500, 502, 503, 504])
def test_only_explicit_transient_statuses_retry(status):
    assert RetryPolicy().decision(status, {}, attempt=1, elapsed_wait=0, now=NOW).retry


def test_fallback_keeps_us_zone_and_allowlist():
    primary = Deployment("primary", "2", "DataZoneStandard", "us")
    candidates = [Deployment("auto", "1", "GlobalStandard", "global", is_router=True),
                  Deployment("unapproved", "2", "DataZoneStandard", "us"),
                  Deployment("eu-backup", "2", "DataZoneStandard", "eu"),
                  Deployment("us-backup", "2", "DataZoneStandard", "us")]
    chosen = choose_fallback(primary, candidates,
                             approved={"primary", "auto", "eu-backup", "us-backup"},
                             required_boundary="us", status_code=429,
                             attempts_exhausted=True, request_replay_safe=True)
    assert chosen == candidates[-1]


@pytest.mark.parametrize("status", [400, 401, 403])
def test_invalid_or_unauthorized_requests_cannot_change_backend(status):
    primary = Deployment("primary", "2", "GlobalStandard", "global")
    fallback = Deployment("backup", "2", "GlobalStandard", "global")
    assert choose_fallback(primary, [fallback], approved={"primary", "backup"},
                           required_boundary="global", status_code=status,
                           attempts_exhausted=True, request_replay_safe=True) is None


def test_zone_workload_stops_when_only_global_fallback_exists():
    primary = Deployment("primary", "2", "DataZoneStandard", "us")
    fallback = Deployment("auto", "1", "GlobalStandard", "global")
    assert choose_fallback(primary, [fallback], approved={"primary", "auto"},
                           required_boundary="us", status_code=503,
                           attempts_exhausted=True, request_replay_safe=True) is None


@pytest.mark.parametrize("exhausted,replay_safe", [(False, True), (True, False)])
def test_fallback_requires_exhausted_attempts_and_replay_safe_request(exhausted, replay_safe):
    primary = Deployment("primary", "2", "GlobalStandard", "global")
    fallback = Deployment("backup", "2", "GlobalStandard", "global")
    assert choose_fallback(primary, [fallback], approved={"primary", "backup"},
                           required_boundary="global", status_code=503,
                           attempts_exhausted=exhausted, request_replay_safe=replay_safe) is None


def test_contradictory_deployment_metadata_is_rejected():
    with pytest.raises(ValueError, match="Global Standard"):
        Deployment("auto", "1", "GlobalStandard", "us")
    with pytest.raises(ValueError, match="version 2"):
        Deployment("v1-zone", "1", "DataZoneStandard", "us")
    primary = Deployment("primary", "2", "GlobalStandard", "global")
    forged = Deployment("primary", "2", "DataZoneStandard", "us")
    with pytest.raises(ValueError, match="conflicting metadata"):
        choose_fallback(primary, [forged], approved={"primary"}, required_boundary="global",
                        status_code=503, attempts_exhausted=True, request_replay_safe=True)

"""Synthetic service metadata for the offline, fail-closed dispatch check."""

from datetime import UTC, datetime

import pytest
from scripts.validation_report import sweep_summary
from scripts.verify_routine_dispatch import measure


def events():
    project = "/api/projects/project"
    routine = project + "/routines/scheduled"
    store = project + "/storage/responses"
    post = "Projects_Wildcard_Post"
    rows = [
        {"path": routine + ":dispatch_async", "OperationName": post},
        {"path": "/anthropic/v1/messages", "OperationName": "Root_Wildcard_Post", "actor": "agent",
         "CorrelationId": "call"},
        {"path": "", "caller": "agent", "model": "claude-haiku-5-5", "hasUsage": True,
         "CorrelationId": "call", "tin": 530, "tout": 800},
        {"path": store, "OperationName": post, "actor": "agent", "ResultSignature": "201"},
        {"path": store + "/response", "OperationName": post, "actor": "agent", "hasResp": True},
        {"path": routine + "/runs"},
    ]
    return [{"TimeGenerated": f"2026-12-17T10:00:0{i}Z", "ResultSignature": "200",
             "hasUsage": False, **row} for i, row in enumerate(rows)]


def verify_rows(rows):
    return measure(rows, start=datetime(2026, 12, 17, 10, tzinfo=UTC),
                   end=datetime(2026, 12, 17, 10, 1, tzinfo=UTC),
                   routine="scheduled", response="response", principal="agent")


def test_link_usage_to_one_request_and_response():
    assert verify_rows(events()) == (530, 800)


@pytest.mark.parametrize("index", range(5))
def test_missing_or_duplicate_event_holds(index):
    rows = events()
    with pytest.raises(ValueError):
        verify_rows(rows + [rows[index]])
    with pytest.raises(ValueError):
        verify_rows(rows[:index] + rows[index + 1:])


@pytest.mark.parametrize("index,key,value", [
    (0, "path", "/api/projects/project/routines/other:dispatch_async"),
    (1, "actor", "another"), (2, "caller", "other"), (2, "CorrelationId", "other"),
    (2, "tin", None), (2, "tout", 801), (2, "tout", True),
    (3, "actor", "different"), (4, "actor", "different"), (4, "ResultSignature", "403"),
    (4, "path", "/api/projects/project/storage/responses/another"),
    (4, "TimeGenerated", "2026-12-17T10:01:02Z"),
])
def test_mismatch_holds(index, key, value):
    rows = events()
    rows[index][key] = value
    with pytest.raises(ValueError):
        verify_rows(rows)


def test_report_includes_reservations_and_rejects_pending_or_duplicate_attempts():
    row = {"number": 50, "attempt": "first", "recorded_usd": 0.0017, "usage_pending": False}
    ledger = {"stop_usd": 15, "rows": [row, {**row, "attempt": "second", "recorded_usd": 0.0004205}]}
    assert sweep_summary(ledger)["recorded_usd_total"] == "0.0021205"
    for update in ({"attempt": "second"}, {"usage_pending": True}, {"recorded_usd": None}):
        with pytest.raises(ValueError):
            sweep_summary({**ledger, "rows": [{**row, **update}, ledger["rows"][1]]})

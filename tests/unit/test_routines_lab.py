import json
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fsi_workshop import routines_lab as lab


def test_exception_snapshot_minimizes_and_selects_unresolved():
    rows = lab.exception_snapshot()
    assert 1 <= len(rows) <= 3
    assert all(row["exception_code"] and row["status"] != "completed" for row in rows)
    assert all("beneficiary" not in row and "debtor" not in row for row in rows)


def test_sweep_payload_has_stable_id_and_bounded_input():
    rows = lab.exception_snapshot(limit=1)
    payload = lab.sweep_payload(rows, business_date="2026-12-07")
    assert lab.content_id(payload) == lab.content_id(lab.sweep_payload(rows, business_date="2026-12-07"))
    assert lab.content_id(payload) != lab.content_id(lab.sweep_payload(rows, business_date="2026-12-08"))
    with pytest.raises(ValueError):
        lab.sweep_payload(rows * 4, business_date="2026-12-07")


def test_pending_record_cannot_be_approved_by_model(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "repo_root", lambda: tmp_path)
    payload = lab.sweep_payload(lab.exception_snapshot(limit=1), business_date="2026-12-07")
    path = lab.retain_pending_review(payload, '{"status":"approved","released":true}')
    record = json.loads(path.read_text())
    assert record["status"] == "pending_human_review"
    assert record["released"] is False
    assert record["approved_by"] is None
    again = lab.retain_pending_review(payload, "A different draft from a duplicate delivery")
    assert again == path
    assert json.loads(path.read_text())["draft"] == record["draft"]


def test_retain_rejects_outside_artifacts(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "repo_root", lambda: tmp_path)
    with pytest.raises(ValueError, match=".artifacts"):
        lab.retain_pending_review("{}", "draft", output_dir=tmp_path / "public")


def test_offline_approval_rejects_maker_and_service_identity():
    record = {"status": "pending_human_review"}
    for actor, makers in [("PAYOPS-01", {"PAYOPS-01"}), ("invented-checker", set())]:
        with pytest.raises(lab.RoutineLabError, match="active human checker"):
            lab.approve_synthetic_review(record, actor=actor, makers=makers)


def test_valid_fixture_is_explicit_simulation_and_cannot_release():
    record = {"status": "pending_human_review", "released": False}
    fixture = lab.approve_synthetic_review(record, actor="PAYCHK-03", makers={"PAYOPS-01"})
    assert fixture["simulation"] is True
    assert fixture["released"] is False
    assert record["status"] == "pending_human_review"


def test_real_sdk_serializes_eight_am_schedule():
    pytest.importorskip("azure.ai.projects")
    definition = lab.routine_definition("fsiws-nb49-hardened", "snapshot")
    assert definition["enabled"] is False
    assert definition["triggers"]["morning_sweep"].as_dict() == {
        "type": "schedule", "cron_expression": "0 8 * * *", "time_zone": "UTC",
    }
    assert definition["action"].as_dict()["input"] == "snapshot"
    with pytest.raises(ValueError, match="isolated"):
        lab.routine_definition("existing-agent", "snapshot")


SAFE_CLOCK = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)  # far from the 08:00 UTC fire


def routine_and_project():
    definition = lab.routine_definition("fsiws-nb49-hardened", "snapshot")
    raw = {"name": "fsiws-nb50-test", **definition}
    raw["action"] = definition["action"].as_dict()
    raw["triggers"] = {k: v.as_dict() for k, v in definition["triggers"].items()}
    raw["authorization"] = definition["authorization"].as_dict()
    routine = SimpleNamespace(name=raw["name"], as_dict=lambda: raw)
    operation = Mock()
    operation.get.return_value = SimpleNamespace(enabled=False)
    operation.dispatch.return_value = SimpleNamespace(dispatch_id="ours")
    project = SimpleNamespace(beta=SimpleNamespace(routines=operation))
    return routine, project, operation


def test_dispatch_disables_on_failure():
    pytest.importorskip("azure.ai.projects")
    routine, project, operation = routine_and_project()
    operation.dispatch.side_effect = RuntimeError("transport failure")
    with pytest.raises(RuntimeError, match="transport failure"):
        lab.dispatch_once(project, routine, "snapshot", now=SAFE_CLOCK)
    assert [call.kwargs["enabled"] for call in operation.create_or_update.call_args_list] == [True, False]
    assert all(call.kwargs["authorization"] == {"identity": "agent"}
               for call in operation.create_or_update.call_args_list)
    enable, disable = operation.create_or_update.call_args_list
    # The service refuses trigger changes after creation (J817); the cron is kept.
    assert enable.kwargs["triggers"] == routine.as_dict()["triggers"]
    assert disable.kwargs["triggers"] == routine.as_dict()["triggers"]
    operation.get.assert_called_once()


def test_dispatch_ignores_unrelated_runs_and_preserves_pending_boundary():
    pytest.importorskip("azure.ai.projects")
    routine, project, operation = routine_and_project()
    unrelated = SimpleNamespace(dispatch_id="someone-else", phase="failed")
    ours = SimpleNamespace(dispatch_id="ours", phase="completed", as_dict=lambda: {"dispatch_id": "ours"})
    operation.list_runs.return_value = [unrelated, ours]
    assert lab.dispatch_once(project, routine, "snapshot", now=SAFE_CLOCK) == {"dispatch_id": "ours"}
    assert operation.create_or_update.call_args.kwargs["enabled"] is False


def test_dispatch_rejects_mutated_payload_before_enabling():
    pytest.importorskip("azure.ai.projects")
    routine, project, operation = routine_and_project()
    with pytest.raises(lab.RoutineLabError, match="match"):
        lab.dispatch_once(project, routine, "changed snapshot")
    operation.create_or_update.assert_not_called()


def test_dispatch_rejects_implicit_identity_before_enabling():
    pytest.importorskip("azure.ai.projects")
    routine, project, operation = routine_and_project()
    routine.as_dict()["authorization"] = {"identity": "user"}
    with pytest.raises(lab.RoutineLabError, match="agent identity"):
        lab.dispatch_once(project, routine, "snapshot")
    operation.create_or_update.assert_not_called()


@pytest.mark.parametrize("clock,allowed", [
    ("2026-12-17T10:12:00+00:00", True),
    ("2026-12-17T07:41:59+00:00", True),   # 18 min 1 s before 08:00 > 180 s + 15 min
    ("2026-12-17T07:42:00+00:00", False),  # exactly 180 s + 15 min before: refused
    ("2026-12-17T07:59:59+00:00", False),
    ("2026-12-17T08:00:00+00:00", True),   # the fire time itself has passed; next is tomorrow
    ("2026-12-17T02:42:00-05:00", False),  # same instant as 07:42 UTC
])
def test_dispatch_refuses_near_the_eight_am_fire_before_enabling(clock, allowed):
    pytest.importorskip("azure.ai.projects")
    routine, project, operation = routine_and_project()
    operation.list_runs.return_value = [SimpleNamespace(
        dispatch_id="ours", phase="completed", as_dict=lambda: {"dispatch_id": "ours"})]
    now = datetime.fromisoformat(clock)
    if allowed:
        assert lab.dispatch_once(project, routine, "snapshot", now=now) == {"dispatch_id": "ours"}
    else:
        with pytest.raises(lab.RoutineLabError, match="08:00"):
            lab.dispatch_once(project, routine, "snapshot", now=now)
        operation.create_or_update.assert_not_called()


def test_dispatch_rejects_a_changed_trigger_and_naive_clock_before_enabling():
    pytest.importorskip("azure.ai.projects")
    routine, project, operation = routine_and_project()
    with pytest.raises(ValueError, match="timezone"):
        lab.dispatch_once(project, routine, "snapshot", now=datetime(2026, 12, 17, 10, 0))
    routine.as_dict()["triggers"]["morning_sweep"]["cron_expression"] = "*/5 * * * *"
    with pytest.raises(lab.RoutineLabError, match="schedule trigger"):
        lab.dispatch_once(project, routine, "snapshot")
    operation.create_or_update.assert_not_called()


def test_existing_routine_tolerates_only_the_service_action_default():
    pytest.importorskip("azure.ai.projects")
    definition = lab.routine_definition("fsiws-nb49-hardened", "snapshot")
    raw = {"description": definition["description"], "enabled": False,
           "authorization": definition["authorization"].as_dict(),
           "action": {**definition["action"].as_dict(), "conversation_mode": "none"},
           "triggers": {k: v.as_dict() for k, v in definition["triggers"].items()}}
    operation = Mock()
    operation.get.return_value = SimpleNamespace(as_dict=lambda: raw)
    project = SimpleNamespace(beta=SimpleNamespace(routines=operation))
    assert lab.create_disabled_routine(project, "fsiws-nb49-hardened", "snapshot") is operation.get.return_value
    for bad in ({"conversation_mode": "new"}, {"store": True}, {"input": "other"}):
        raw["action"] = {**definition["action"].as_dict(), **bad}
        with pytest.raises(lab.RoutineLabError, match="does not match"):
            lab.create_disabled_routine(project, "fsiws-nb49-hardened", "snapshot")
    raw["action"] = {k: v for k, v in definition["action"].as_dict().items() if k != "input"}
    with pytest.raises(lab.RoutineLabError, match="does not match"):
        lab.create_disabled_routine(project, "fsiws-nb49-hardened", "snapshot")
    operation.create_or_update.assert_not_called()

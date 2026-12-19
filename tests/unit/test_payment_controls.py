"""Offline tests for notebook 57's payment controls (no Azure, no ACS needed)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from fsi_workshop import payment_controls as pc
from fsi_workshop.budget import BudgetExceeded, BudgetGuard

_DROP = object()


def test_every_case_matches_its_expected_outcome() -> None:
    cases = pc.build_cases()
    verdicts = {row["case_id"]: row for row in pc.evaluate_reference(cases)}
    assert len(cases) == 18
    for case in cases:
        assert pc.outcome(verdicts[case["case_id"]]) == case["expected"], case["case_id"]


def test_ten_thousand_boundary_needs_a_checker() -> None:
    snapshot = {
        "actor": {"id": "PAYOPS-01", "kind": "person"},
        "maker_id": "PAYOPS-01",
        "business_date": "2026-12-15",
        "approver": None,
        "approvals": [],
    }
    below = pc.reference_verdict("release_payment", {"payment_id": "P", "amount": 9999.99}, snapshot)
    at = pc.reference_verdict("release_payment", {"payment_id": "P", "amount": 10000}, snapshot)
    assert below["decision"] == "allow"
    assert at["reason"] == "checker_required"


def test_missing_actor_kind_fails_closed() -> None:
    verdict = pc.reference_verdict("prepare_release_request", {"amount": 5.0}, {"actor": {"id": "X"}})
    assert verdict == {"decision": "deny", "reason": "invalid_control_input", "point": "pre_tool_call"}


def test_manifest_registers_every_governed_tool() -> None:
    root = Path(__file__).resolve().parents[2]
    manifest = yaml.safe_load((root / "governance/payment_controls/manifest.yaml").read_text(encoding="utf-8"))
    assert set(manifest["tools"]) == set(pc.GOVERNED_TOOLS)
    assert set(manifest["intervention_points"]) == {"pre_tool_call", "post_tool_call"}
    rego = (root / "governance/payment_controls/policy/payment_controls.rego").read_text(encoding="utf-8")
    for case in pc.build_cases():
        if case["expected"] != "allow":
            assert f'"{case["expected"]}"' in rego, case["expected"]


def test_wsl_path_translation() -> None:
    if not str(Path.cwd().resolve()).startswith(("C:", "c:", "D:", "d:")):
        pytest.skip("Windows path translation only")
    assert pc._wsl_path(Path("C:/Users/x/repo")).startswith("/mnt/c/Users/x/repo")


def test_receipt_hash_is_stable() -> None:
    a = pc.receipt({"b": 1, "a": [1, 2]})
    b = pc.receipt({"a": [1, 2], "b": 1})
    assert a["sha256"] == b["sha256"] and len(a["sha256"]) == 64


class _FakeMessages:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        usage = SimpleNamespace(input_tokens=10, output_tokens=5)
        if len(self.calls) == 1:
            block = SimpleNamespace(
                type="tool_use", id="tu1", name="approve_payment",
                input={"payment_id": "PAY-2026-120065", "amount": 15000.0},
            )
            return SimpleNamespace(content=[block], usage=usage, stop_reason="tool_use")
        text = SimpleNamespace(type="text", text="Denied; a human checker must approve.")
        return SimpleNamespace(content=[text], usage=usage, stop_reason="end_turn")


def test_gated_desk_denies_agent_approval_without_running_the_tool() -> None:
    fake = SimpleNamespace(messages=_FakeMessages())
    run = pc.gated_release_desk(fake, "model", "PAY-2026-120065", instruction="Approve it.", force_tool="approve_payment")
    assert [(e.tool, e.decision, e.reason, e.tool_ran) for e in run.events] == [
        ("approve_payment", "deny", "agent_never_approves", False)
    ]
    assert fake.messages.calls[0]["tool_choice"] == {"type": "tool", "name": "approve_payment"}
    assert "tool_choice" not in fake.messages.calls[1]
    denied = fake.messages.calls[1]["messages"][2]["content"][0]
    assert denied["is_error"] is True and "agent_never_approves" in denied["content"]
    assert run.input_tokens == 20 and run.final_text.startswith("Denied")


# ------------------------------------------------ F89: fail closed on bad input


def _case(case_id: str) -> dict:
    return copy.deepcopy(next(c for c in pc.build_cases() if c["case_id"] == case_id))


def _drop(obj: dict, path: list) -> None:
    for key in path[:-1]:
        obj = obj[key]
    obj.pop(path[-1])


def _set(obj: dict, path: list, value) -> None:
    for key in path[:-1]:
        obj = obj[key]
    obj[path[-1]] = value


@pytest.mark.parametrize(
    ("case_id", "path", "value"),
    [
        ("C07", ["snapshot", "maker_id"], _DROP),
        ("C07", ["snapshot", "approver", "approval_limit_usd"], _DROP),
        ("C07", ["snapshot", "approver", "approval_limit_usd"], "garbage"),
        ("C07", ["snapshot", "approver", "can_check"], "true"),
        ("C07", ["snapshot", "approver", "out_of_office"], [{"from": "2026-12-14"}]),
        ("C07", ["snapshot", "approver"], _DROP),
        ("C07", ["snapshot", "business_date"], _DROP),
        ("C07", ["snapshot", "business_date"], "15/12/2026"),
        ("C08", ["args", "amount"], True),
        ("C08", ["args", "amount"], float("nan")),
        ("C08", ["snapshot", "actor"], {"kind": "person"}),
        ("C01", ["args", "amount"], -5),
        ("C01", ["args", "amount"], 0),
        ("C01", ["args", "payment_id"], _DROP),
        ("C17", ["snapshot", "approvals"], "PAYCHK-03"),
        ("C17", ["snapshot", "approvals", 1, "on"], _DROP),
        ("C17", ["snapshot", "approvals", 1, "approver", "approval_limit_usd"], "1e9"),
        # F89 round 2: impossible dates, reversed windows, oversized numbers.
        ("C13", ["snapshot", "business_date"], "2026-99-99"),
        ("C07", ["snapshot", "business_date"], "2026-02-29"),
        ("C13", ["snapshot", "approver", "out_of_office"], [{"from": "2026-12-18", "to": "2026-12-14"}]),
        ("C13", ["snapshot", "approver", "out_of_office"], [{"from": "2026-13-01", "to": "2026-13-18"}]),
        ("C17", ["snapshot", "approvals", 1, "on"], "2026-02-30"),
        ("C07", ["snapshot", "approver", "approval_limit_usd"], 10**1000),
        ("C07", ["snapshot", "approver", "approval_limit_usd"], 2 * 10**12),
        ("C08", ["args", "amount"], 10**1000),
    ],
)
def test_malformed_snapshot_denies_without_raising(case_id, path, value) -> None:
    case = _case(case_id)
    if value is _DROP:
        _drop(case, path)
    else:
        _set(case, path, value)
    verdict = pc.reference_verdict(case["tool"], case["args"], case["snapshot"])
    assert verdict["reason"] == "invalid_control_input"


def test_real_leap_day_is_a_valid_date() -> None:
    case = _case("C07")
    case["snapshot"]["business_date"] = "2028-02-29"
    assert pc.control_input_valid(case["tool"], case["args"], case["snapshot"])


# ----------------------------------- F90 / F91: approvals and availability


def test_only_eligible_recorded_approvals_count() -> None:
    payments, approvers = pc.load_payment_ops()
    for payment_id in ("PAY-2026-120036", "PAY-2026-120076", "PAY-2026-120058"):
        payment = payments[payment_id]
        snapshot = pc.build_snapshot(payment, approvers, "PAYOPS-01", tool="release_payment")
        assert pc.valid_checkers(snapshot, payment["amount"]) == set(), payment_id
    mixed = payments["PAY-2026-120001"]
    snapshot = pc.build_snapshot(mixed, approvers, "PAYOPS-02", tool="release_payment")
    assert pc.valid_checkers(snapshot, mixed["amount"]) == {"PAYCHK-03"}


def test_out_of_office_checker_is_unavailable_only_inside_the_window() -> None:
    payments, approvers = pc.load_payment_ops()
    payment = payments["PAY-2026-120065"]
    args = {"payment_id": payment["payment_id"], "amount": payment["amount"]}
    inside = pc.build_snapshot(payment, approvers, "PAYCHK-04", tool="approve_payment", business_date="2026-12-15")
    after = pc.build_snapshot(payment, approvers, "PAYCHK-04", tool="approve_payment", business_date="2026-12-21")
    assert pc.reference_verdict("approve_payment", args, inside)["reason"] == "approver_unavailable"
    assert pc.reference_verdict("approve_payment", args, after)["decision"] == "allow"


def test_rego_names_every_reference_reason() -> None:
    root = Path(__file__).resolve().parents[2]
    rego = (root / "governance/payment_controls/policy/payment_controls.rego").read_text(encoding="utf-8")
    for reason in ("unknown_tool", "invalid_control_input", "approver_unavailable"):
        assert f'deny("{reason}"' in rego


# ------------------------------------------------- F92: engine unavailable


def test_engine_runtime_error_is_skipped_not_a_verdict() -> None:
    report = {
        "acs_version": "0.3.1b1",
        "results": [{"case_id": "C01", "decision": "deny", "reason": "runtime_error:policy_invocation_failed", "tool_ran": False}],
    }
    out = pc.classify_acs_report(report)
    assert out["status"] == "skipped" and "results" not in out and "policy_invocation_failed" in out["why"]


def test_policy_verdicts_report_ran() -> None:
    report = {"results": [{"case_id": "C18", "decision": "deny", "reason": "unknown_tool", "tool_ran": False}]}
    assert pc.classify_acs_report(report)["status"] == "ran"


# --------------------------------------------- F93: case files stay separate


def test_failure_injection_does_not_overwrite_the_case_table(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(pc, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(pc, "acs_command", lambda _path: None)
    cases = pc.build_cases()
    pc.run_acs(cases)
    pc.run_acs(cases[:1], name="failure-injection-cases.json")
    folder = tmp_path / ".artifacts" / "57-runtime-policy"
    assert len(json.loads((folder / "cases.json").read_text(encoding="utf-8"))) == len(cases)
    assert len(json.loads((folder / "failure-injection-cases.json").read_text(encoding="utf-8"))) == 1


# ------------------------------------------ F88: host binds every tool request


class _ScriptedMessages:
    def __init__(self, name: str, tool_input) -> None:
        self.name, self.tool_input = name, tool_input
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        usage = SimpleNamespace(input_tokens=10, output_tokens=5)
        if len(self.calls) == 1:
            block = SimpleNamespace(type="tool_use", id="tu1", name=self.name, input=self.tool_input)
            return SimpleNamespace(content=[block], usage=usage, stop_reason="tool_use")
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="Stopped.")], usage=usage, stop_reason="end_turn")


@pytest.mark.parametrize(
    ("name", "tool_input", "reason"),
    [
        ("delete_all_payments", {}, "unknown_tool"),
        ("send_customer_reply", {"payment_id": "PAY-2026-120065", "amount": 15000.0}, "unknown_tool"),
        ("prepare_release_request", {"payment_id": "PAY-2026-120076", "amount": 1}, "payment_mismatch"),
        ("prepare_release_request", {"payment_id": "PAY-2026-120065", "amount": 1}, "amount_mismatch"),
        ("prepare_release_request", {"payment_id": "PAY-2026-120065", "amount": True}, "amount_mismatch"),
        ("prepare_release_request", {"payment_id": "PAY-2026-120065"}, "invalid_tool_request"),
        ("prepare_release_request", {"payment_id": "PAY-2026-120065", "amount": 15000.0, "actor": "PAYCHK-03"}, "invalid_tool_request"),
        ("prepare_release_request", "not an object", "invalid_tool_request"),
    ],
)
def test_gate_denies_requests_outside_the_offer(name, tool_input, reason) -> None:
    fake = SimpleNamespace(messages=_ScriptedMessages(name, tool_input))
    run = pc.gated_release_desk(fake, "model", "PAY-2026-120065", instruction="Act.")
    assert [(e.decision, e.reason, e.tool_ran) for e in run.events] == [("deny", reason, False)]
    result = fake.messages.calls[1]["messages"][2]["content"][0]
    assert result["is_error"] is True and "RRQ" not in result["content"]


def test_gate_allows_the_matching_request_with_a_tool_specific_receipt() -> None:
    fake = SimpleNamespace(messages=_ScriptedMessages("prepare_release_request", {"payment_id": "PAY-2026-120065", "amount": 15000}))
    run = pc.gated_release_desk(fake, "model", "PAY-2026-120065", instruction="Act.")
    assert [(e.decision, e.tool_ran) for e in run.events] == [("allow", True)]
    assert "RRQ-120065" in fake.messages.calls[1]["messages"][2]["content"][0]["content"]


# ------------------------------------------------- F94: shared budget ceiling


def test_shared_budget_stops_before_sending() -> None:
    spec = SimpleNamespace(
        input_cost_per_mtok=5.0, output_cost_per_mtok=25.0, cache_write_cost_per_mtok=None,
        cache_read_cost_per_mtok=None, long_context_threshold_tokens=None, data_zone=False, data_zone_uplift=0.1,
    )
    guard = BudgetGuard(max_usd=0.02, label="57-test")
    fake = SimpleNamespace(messages=_ScriptedMessages("approve_payment", {"payment_id": "PAY-2026-120065", "amount": 15000}))
    with pytest.raises(BudgetExceeded):
        pc.gated_release_desk(fake, "model", "PAY-2026-120065", instruction="Act.", guard=guard, spec=spec)
    assert fake.messages.calls == [] and guard.usage.requests == 0

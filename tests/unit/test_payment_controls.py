"""Offline tests for notebook 57's payment controls (no Azure, no ACS needed)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from fsi_workshop import payment_controls as pc


def test_every_case_matches_its_expected_outcome() -> None:
    cases = pc.build_cases()
    verdicts = {row["case_id"]: row for row in pc.evaluate_reference(cases)}
    assert len(cases) == 12
    for case in cases:
        assert pc.outcome(verdicts[case["case_id"]]) == case["expected"], case["case_id"]


def test_ten_thousand_boundary_needs_a_checker() -> None:
    snapshot = {"actor": {"id": "PAYOPS-01", "kind": "person"}, "maker_id": "PAYOPS-01", "approvals": []}
    below = pc.reference_verdict("release_payment", {"amount": 9999.99}, snapshot)
    at = pc.reference_verdict("release_payment", {"amount": 10000}, snapshot)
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

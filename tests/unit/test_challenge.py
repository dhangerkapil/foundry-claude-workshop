"""Offline checks for the release exercise shared with the workshop hub."""

import io
import json
import re
import sys

import pytest
import yaml

from fsi_workshop import capstone, challenge
from fsi_workshop import payment_controls as pc
from fsi_workshop.config import repo_root
from fsi_workshop.data import load_text


def test_fixture_matches_lab_57_on_tidewaters_wire() -> None:
    payments, directory = pc.load_payment_ops()
    wire = payments["PAY-2026-120003"]
    customer = capstone.anchor_customer()
    assert customer["display_name"] == "Tidewater Provisions LLC"
    assert wire["debtor"]["customer_id"] == customer["customer_id"]
    assert not capstone.onboarding_screen(customer)["screen"]["potential_match"]
    packet = capstone.linked_ids(capstone.anchor_links(), "loan_packet")[0]
    credit = capstone.credit_route(packet, customer["customer_id"])
    assert credit["request"]["amount"] == 650_000
    assert credit["route"] == "hold_financial_crime_review"

    # Reconstruct from committed D07 evidence, independently of the fixture generator.
    expected = []
    for key, amount, actor, checked in (
        ("below", 9_999, "human", False),
        ("threshold", 10_000, "human", False),
        ("checked", 10_000, "human", True),
        ("agent", 10_000, "agent", True),
    ):
        actor_id = {"human": "PAYOPS-02", "agent": "AGT-016"}[actor]
        snapshot = pc.build_snapshot(wire, directory, actor_id, tool="release_payment")
        assert challenge.ACTORS[snapshot["actor"]["kind"]] == actor
        if not checked:
            snapshot["approvals"] = []
        checkers = pc.valid_checkers(snapshot, amount)
        assert checkers == ({"PAYCHK-03"} if checked else set())
        args = {"payment_id": wire["payment_id"], "amount": amount}
        verdict = pc.reference_verdict("release_payment", args, snapshot)
        expected.append({
            "id": key, "amount": amount, "actor": actor, "checkers": len(checkers),
            "decision": verdict["decision"], "reason": verdict["reason"],
        })
    assert json.loads(load_text("payment_challenge.json")) == {"cases": expected}
    assert challenge.release_cases(payments, directory) == expected
    assert [(r["decision"], r["reason"]) for r in expected] == [
        ("allow", None), ("deny", "checker_required"),
        ("allow", None), ("deny", "agent_never_releases"),
    ]


@pytest.mark.parametrize("first", ["1", "2"])
def test_predictions_and_local_handoff(first, monkeypatch, tmp_path, capsys) -> None:
    monkeypatch.setattr(challenge, "repo_root", lambda: tmp_path)
    answers = f"maybe\nallow\n{first}\nallow\nallow\ndeny\nAGT-016\n2\n"
    monkeypatch.setattr(sys, "stdin", io.StringIO(answers))
    challenge.play()
    output = capsys.readouterr().out
    assert output.count("Choose one of the listed options") == 2
    assert output.count("Correct.") == 3
    opening = output.split("Predict the gate's decision", 1)[0]
    assert "$10,000" in opening and "eligible checker approvals 0" in opening
    assert not any(spoiler in opening for spoiler in ("CP-8", "$9,999", "checker_required", "or more"))
    assert output.index("agent_never_releases") < output.index("CP-8")
    assert "You chose allow. The gate says deny (checker_required)" in output
    assert "deny (agent_never_releases)" in output
    assert "sanctions/name screening, funds and duplicate checks already passed" in output
    assert "No payment made" in output
    assert (output.index("lower only") < output.index("add one checker")) == (first == "1")

    saved = json.loads((tmp_path / challenge.ARTIFACT).read_text(encoding="utf-8"))
    envelope = saved["workshopImport"]
    assert "challenge" in envelope["metadata"]["source"]
    assert envelope["metadata"]["formatVersion"] == "1.0"
    pillars = envelope["configuration"]["pillars"]
    assert list(pillars) == ["tools-mcp-skills"]
    tasks = pillars["tools-mcp-skills"]["taskOverrides"]
    assert list(tasks) == ["TLS-002"]
    entry = tasks["TLS-002"]
    assert capstone.validate_override(entry) == []
    assert entry["status"] == "not-reviewed"
    assert entry["suggestedStatus"] == "follow-up"
    assert entry["owner"] == "Payments control owner"
    assert "AGT-016" not in json.dumps(saved)
    for fact in ("$9,999", "$10,000", "checker_required", "agent_never_releases", "No payment made"):
        assert fact in entry["evidence"]


def test_no_handoff_for_an_agent_or_interrupted_run(monkeypatch, tmp_path, capsys) -> None:
    monkeypatch.setattr(challenge, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["challenge"])
    monkeypatch.setattr(sys, "stdin", io.StringIO("deny\n1\nallow\nallow\ndeny\nAGT-016\n"))
    assert challenge.main() == 1
    assert "Stopped" in capsys.readouterr().err
    assert not (tmp_path / challenge.ARTIFACT).exists()
    with pytest.raises(ValueError, match="human"):
        challenge.handoff(challenge.release_cases(*pc.load_payment_ops()), "AGT-016")


def test_stale_fixture_cannot_overwrite_evidence(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(challenge, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(challenge, "load_text", lambda _: '{"cases":[]}')
    saved = tmp_path / challenge.ARTIFACT
    saved.parent.mkdir(parents=True)
    saved.write_text("prior export", encoding="utf-8")
    with pytest.raises(ValueError, match="differ from lab 57"):
        challenge.play()
    assert saved.read_text(encoding="utf-8") == "prior export"


@pytest.mark.parametrize(("source", "task_id"), [
    ("catalog/tasks/tools-mcp-skills.yaml", "TLS-002"),
    ("catalog/tasks/secure-govern.yaml", "SEC-005"),
    ("docs/14-secure-and-govern.md", None),
])
def test_four_eyes_threshold_includes_exactly_ten_thousand(
    source: str, task_id: str | None,
) -> None:
    text = (repo_root() / source).read_text(encoding="utf-8")
    assert not re.search(r"\bover\s+\$?10,000\b", text, re.IGNORECASE)
    if task_id:
        tasks = yaml.safe_load(text)["tasks"]
        text = next(task["fsi_angle"] for task in tasks if task["id"] == task_id)
    assert "$10,000 or more" in text

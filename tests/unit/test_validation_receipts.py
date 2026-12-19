"""A report must not promote stale, partial or tampered notebooks to live evidence."""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import validation_report as report  # noqa: E402


@pytest.fixture
def ledger(tmp_path: Path) -> dict:
    folder = tmp_path / "01-labs"
    folder.mkdir()
    rows = []
    for number in range(1, 63):
        path = folder / f"{number:02d}-lesson.ipynb"
        path.write_text(
            json.dumps(
                {
                    "cells": [
                        {
                            "cell_type": "code",
                            "source": ["print('ok')"],
                            "execution_count": None,
                            "outputs": [],
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        rows.append(
            {
                "number": number,
                "path": path.relative_to(tmp_path).as_posix(),
                "status": "pending",
                "mode": "pending",
            }
        )
    return {
        "schema_version": 1,
        "candidate": {"commit": "a" * 40, "tree": "b" * 40},
        "recorded_at": dt.datetime.now(dt.UTC).isoformat(),
        "environment": {"python": "3.13.18", "packages": {"anthropic": "2.20.0"}},
        "notebooks": rows,
    }


def completed(ledger: dict, root: Path, number: int = 2) -> dict:
    row = ledger["notebooks"][number - 1]
    source = root / row["path"]
    notebook = json.loads(source.read_text(encoding="utf-8"))
    notebook["cells"][0]["execution_count"] = 1
    notebook["cells"][0]["outputs"] = [
        {"output_type": "stream", "name": "stdout", "text": ["ok\n"]}
    ]
    evidence = root / ".artifacts" / f"{number:02d}.ipynb"
    evidence.parent.mkdir(exist_ok=True)
    evidence.write_text(json.dumps(notebook), encoding="utf-8")
    stamp = (dt.datetime.fromisoformat(ledger["recorded_at"]) - dt.timedelta(seconds=1)).isoformat()
    row.update(
        {
            "status": "passed",
            "mode": "real_service",
            "candidate_commit": ledger["candidate"]["commit"],
            "started_at": stamp,
            "finished_at": stamp,
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "evidence_path": evidence.relative_to(root).as_posix(),
            "evidence_sha256": hashlib.sha256(evidence.read_bytes()).hexdigest(),
            "runner_exit_code": 0,
            "check_executed_exit_code": 0,
            "models": [{"model": "claude-haiku-5-5", "version": "2"}],
            "acceptance": {
                "full_notebook": True,
                "required_cells_skipped": 0,
                "uncaught_errors": 0,
                "network_evidence": True,
            },
        }
    )
    return row


def test_pending_and_unknown_cost_are_never_success(ledger: dict, tmp_path: Path) -> None:
    lines, complete = report._receipt_section(ledger, tmp_path)
    text = "\n".join(lines)
    assert "0/62 notebooks have accepted" in text
    assert text.count("| PENDING |") == 62
    assert "unknown / unknown / unknown / unknown | unknown" in text
    assert not complete


def test_runner_success_without_acceptance_remains_unverified(ledger: dict, tmp_path: Path) -> None:
    row = ledger["notebooks"][1]
    row.update(status="unverified", runner_exit_code=0)
    lines, complete = report._receipt_section(ledger, tmp_path)
    assert "0/62 notebooks have accepted" in "\n".join(lines)
    assert "| UNVERIFIED |" in "\n".join(lines)
    assert not complete


@pytest.mark.parametrize(
    "change", ["missing_hash", "different_candidate", "old", "fallback", "runner_only", "skip"]
)
def test_claimed_pass_requires_current_full_service_receipt(
    ledger: dict, tmp_path: Path, change: str
) -> None:
    row = completed(ledger, tmp_path)
    if change == "missing_hash":
        del row["evidence_sha256"]
    elif change == "different_candidate":
        row["candidate_commit"] = "c" * 40
    elif change == "old":
        row["started_at"] = (dt.datetime.now(dt.UTC) - dt.timedelta(days=30)).isoformat()
    elif change == "fallback":
        row["mode"] = "fallback"
    elif change == "runner_only":
        row["acceptance"]["network_evidence"] = False
    else:
        row["acceptance"]["required_cells_skipped"] = 1
    lines, complete = report._receipt_section(ledger, tmp_path)
    assert "0/62 notebooks have accepted" in "\n".join(lines)
    assert "| UNVERIFIED |" in "\n".join(lines)
    assert not complete


def test_tampered_executed_notebook_and_changed_source_are_rejected(
    ledger: dict, tmp_path: Path
) -> None:
    row = completed(ledger, tmp_path)
    clean = copy.deepcopy(ledger)
    (tmp_path / row["evidence_path"]).write_text("tampered", encoding="utf-8")
    assert "evidence SHA256 does not match" in "\n".join(
        report._receipt_section(ledger, tmp_path)[0]
    )
    (tmp_path / row["path"]).write_text("changed source", encoding="utf-8")
    assert "published notebook changed" in "\n".join(report._receipt_section(clean, tmp_path)[0])


def test_claimed_full_run_cannot_hide_an_unexecuted_cell(ledger: dict, tmp_path: Path) -> None:
    row = completed(ledger, tmp_path)
    evidence = tmp_path / row["evidence_path"]
    notebook = json.loads(evidence.read_text(encoding="utf-8"))
    notebook["cells"][0]["execution_count"] = None
    evidence.write_text(json.dumps(notebook), encoding="utf-8")
    row["evidence_sha256"] = hashlib.sha256(evidence.read_bytes()).hexdigest()
    assert "unexecuted code cells" in "\n".join(report._receipt_section(ledger, tmp_path)[0])


def test_local_and_control_plane_require_their_specific_evidence(
    ledger: dict, tmp_path: Path
) -> None:
    local = completed(ledger, tmp_path, 27)
    local.update({"mode": "local_by_design", "models": []})
    local["acceptance"]["model_sends"] = 0
    control = completed(ledger, tmp_path, 1)
    control.update({"mode": "control_plane", "models": []})
    control["acceptance"]["control_plane_evidence"] = True
    lines, complete = report._receipt_section(ledger, tmp_path)
    assert "2/62 notebooks have accepted" in "\n".join(lines)
    assert not complete


def test_exact_manifest_and_private_receipt_scope_are_required(
    ledger: dict, tmp_path: Path
) -> None:
    duplicated = copy.deepcopy(ledger)
    duplicated["notebooks"][-1] = duplicated["notebooks"][0]
    with pytest.raises(ValueError, match="exactly once"):
        report._receipt_section(duplicated, tmp_path)
    row = completed(ledger, tmp_path)
    row["evidence_path"] = "../outside.json"
    assert "inside this checkout" in "\n".join(report._receipt_section(ledger, tmp_path)[0])


def test_gate_receipt_hash_checked_without_copying_sensitive_log(
    ledger: dict, tmp_path: Path
) -> None:
    output = tmp_path / ".artifacts" / "audit.log"
    output.parent.mkdir()
    output.write_text("PRIVATE_LOG_CONTENT", encoding="utf-8")
    ledger["gates"] = [
        {
            "label": "pip-audit",
            "python": "3.13.18",
            "recorded_at": ledger["recorded_at"],
            "exit_code": 0,
            "output_path": ".artifacts/audit.log",
            "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        }
    ]
    text = "\n".join(report._receipt_section(ledger, tmp_path)[0])
    assert "SHA256 verified" in text
    assert "PRIVATE_LOG_CONTENT" not in text
    output.write_text("modified", encoding="utf-8")
    assert "UNVERIFIED" in "\n".join(report._receipt_section(ledger, tmp_path)[0])

"""Approval denial, bounded disclosure, audit integrity and real MCP transport."""

from __future__ import annotations

import io
import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import pytest

from fsi_workshop.banking_mcp import (
    READ_TOOLS,
    AuditChain,
    BankingReadService,
    ReadPolicy,
    stdio_exercise,
    verify_audit,
)
from fsi_workshop.config import repo_root
from fsi_workshop.data import load_dataset


@pytest.fixture
def service(tmp_path: Path) -> BankingReadService:
    return BankingReadService(load_dataset("accounts_transactions"),
                              ReadPolicy(frozenset({"MB-ACC-200001"})),
                              AuditChain(tmp_path / "audit.jsonl"))


def test_denies_without_trusted_host_grant(tmp_path: Path) -> None:
    bank = BankingReadService(load_dataset("accounts_transactions"), ReadPolicy(),
                              AuditChain(tmp_path / "audit.jsonl"))
    with pytest.raises(PermissionError, match="Read policy denied"):
        bank.dispatch("get_account", {"account_id": "MB-ACC-200001"})
    records = [json.loads(line) for line in bank.audit.path.read_text().splitlines()]
    assert records[-1]["decision"] == "denied"


@pytest.mark.parametrize("tool, arguments", [
    ("get_account", {"account_id": "MB-ACC-200002"}),
    ("release_payment", {"account_id": "MB-ACC-200001"}),
    ("approve_read", {"account_id": "MB-ACC-200001"}),
])
def test_does_not_accept_account_or_tool_escalation(service, tool, arguments) -> None:
    with pytest.raises(PermissionError):
        service.dispatch(tool, arguments)


def test_tool_cannot_self_approve(service) -> None:
    with pytest.raises(ValueError, match="approval cannot be supplied"):
        service.dispatch("get_account", {"account_id": "MB-ACC-200001", "approved": True})


def test_d02_is_projected_without_full_card_history_or_counterparties(service) -> None:
    account = service.dispatch("get_account", {"account_id": "MB-ACC-200001"})
    assert account["customer_id"] == "MFG-C-10001"
    assert "card" not in account and "history" not in account
    result = service.dispatch("list_transactions", {"account_id": "MB-ACC-200001", "limit": 3})
    assert result["returned"] == len(result["transactions"]) == 3
    assert result["truncated"] is True
    assert result["total_available"] > 3
    assert all("counterparty" not in row and "merchant" not in row
               for row in result["transactions"])
    assert all(row["account_id"] == "MB-ACC-200001" for row in result["transactions"])
    moments = [row["booked_at"] for row in result["transactions"]]
    assert moments == sorted(moments, reverse=True)


@pytest.mark.parametrize("limit", [0, -1, 21, True, 1.5, "3"])
def test_cannot_bypass_output_bound(service, limit) -> None:
    with pytest.raises(ValueError, match="integer from 1 to 20"):
        service.dispatch("list_transactions", {"account_id": "MB-ACC-200001", "limit": limit})


def test_rejects_nonsynthetic_data(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="explicitly synthetic"):
        BankingReadService([{"synthetic": False}], ReadPolicy(), AuditChain(tmp_path / "a.jsonl"))


def test_audit_detects_modified_content_and_tail_truncation(service) -> None:
    service.dispatch("get_account", {"account_id": "MB-ACC-200001"})
    tail = service.audit.tail
    assert verify_audit(service.audit.path, expected_tail=tail)["records"] == 2
    lines = service.audit.path.read_text().splitlines()
    changed = json.loads(lines[-1])
    changed["decision"] = "denied"
    service.audit.path.write_text(lines[0] + "\n" + json.dumps(changed) + "\n")
    with pytest.raises(ValueError, match="content digest"):
        verify_audit(service.audit.path, expected_tail=tail)
    service.audit.path.write_text(lines[0] + "\n")
    with pytest.raises(ValueError, match="tail mismatch"):
        verify_audit(service.audit.path, expected_tail=tail)


@pytest.mark.asyncio
async def test_actual_stdio_inventory_and_approval_boundary(monkeypatch) -> None:
    pytest.importorskip("mcp.server.mcpserver")
    import mcp.client.stdio as stdio_module

    real_transport = stdio_module.stdio_client
    notebook_stderr = io.StringIO()
    stderr_files = []

    @asynccontextmanager
    async def notebook_transport(parameters, errlog=notebook_stderr):
        # Simulate MCP imported with Jupyter stderr as its bound default. This
        # raises UnsupportedOperation without the helper's explicit real file.
        assert errlog.fileno() >= 0
        stderr_files.append(errlog)
        async with real_transport(parameters, errlog=errlog) as streams:
            yield streams

    monkeypatch.setattr(stdio_module, "stdio_client", notebook_transport)
    audit_dir = repo_root() / ".artifacts" / "nb40-tests" / uuid.uuid4().hex
    result = await stdio_exercise(account_id="MB-ACC-200001", audit_dir=audit_dir)
    assert len(stderr_files) == 1 and stderr_files[0].closed
    assert len(list(audit_dir.glob("stderr-*.log"))) == 1
    assert set(result["tools"]) == READ_TOOLS
    assert result["account"]["synthetic"] is True
    assert result["unapproved_account_denied"] and result["write_tool_absent"]
    assert result["self_approval_denied"] and result["oversized_query_denied"]
    receipts = list(audit_dir.glob("*.jsonl"))
    assert len(receipts) == 1
    assert verify_audit(receipts[0])["records"] == 7
    records = [json.loads(line) for line in receipts[0].read_text().splitlines()]
    assert any(row["tool"] == "release_payment" and row["decision"] == "denied"
               for row in records)

"""Read-only D02 MCP tools with a trusted, deny-by-default startup policy.

The stdio transport is local: OS process ownership is the trust boundary, not an
Entra-authenticated remote service. An MCP caller cannot change the policy. This
PoC does not implement a payment, SAR-filing, account-write or approval tool.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import uuid
from contextlib import AsyncExitStack
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

from fsi_workshop.config import repo_root
from fsi_workshop.data import load_dataset

READ_TOOLS = frozenset({"get_account", "list_transactions"})
MAX_TRANSACTIONS = 20


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


@dataclass(frozen=True)
class ReadPolicy:
    """Application approval fixture, fixed before the server accepts requests.

    ``approved_by`` is a teaching label, not an authenticated human identity.
    Real deployments need an independently authenticated policy service.
    """

    allowed_accounts: frozenset[str] = frozenset()
    approved_by: str = "workshop-policy-fixture"

    def __post_init__(self) -> None:
        object.__setattr__(self, "allowed_accounts", frozenset(self.allowed_accounts))

    def permits(self, tool: str, account_id: str) -> bool:
        return tool in READ_TOOLS and account_id in self.allowed_accounts


class AuditChain:
    """Hash-linked local receipts; retain the returned tail outside this file.

    Hash linking detects accidental changes and, with a trusted tail, rewrites or
    truncation. It is not a signature or a substitute for access-controlled logs.
    """

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8"):
            pass
        self.path = path
        self.tail = "0" * 64
        self.count = 0
        self._lock = Lock()

    def append(self, *, tool: str, arguments: dict[str, Any], decision: str) -> None:
        with self._lock:
            record = {
                "sequence": self.count + 1,
                "at": datetime.now(UTC).isoformat(),
                "tool": tool,
                "arguments_sha256": hashlib.sha256(_canonical(arguments).encode()).hexdigest(),
                "decision": decision,
                "previous_sha256": self.tail,
            }
            digest = hashlib.sha256(_canonical(record).encode()).hexdigest()
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(_canonical({**record, "sha256": digest}) + "\n")
                stream.flush()
            self.tail, self.count = digest, self.count + 1


def verify_audit(path: Path, *, expected_tail: str | None = None) -> dict[str, Any]:
    """Validate link order and optional independently retained final digest."""
    previous = "0" * 64
    count = 0
    for count, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        record = json.loads(line)
        digest = record.pop("sha256")
        if record["sequence"] != count or record["previous_sha256"] != previous:
            raise ValueError("Audit sequence or previous digest mismatch")
        if hashlib.sha256(_canonical(record).encode()).hexdigest() != digest:
            raise ValueError("Audit content digest mismatch")
        previous = digest
    if expected_tail is not None and previous != expected_tail:
        raise ValueError("Audit tail mismatch: truncation or replacement detected")
    return {"records": count, "tail_sha256": previous}


class BankingReadService:
    """Project only authorized synthetic records; never return raw customer PII."""

    def __init__(self, rows: list[dict[str, Any]], policy: ReadPolicy, audit: AuditChain):
        if not rows or any(row.get("synthetic") is not True for row in rows):
            raise ValueError("D02 must contain only explicitly synthetic records")
        # Copy the input so callers cannot mutate the service's records afterwards.
        self._rows: list[dict[str, Any]] = json.loads(json.dumps(rows))
        self.policy, self.audit = policy, audit
        self.audit.append(tool="policy", arguments={
            "allowed_accounts": sorted(policy.allowed_accounts), "approved_by": policy.approved_by,
        }, decision="configured")

    def validate_request(self, tool: str, arguments: dict[str, Any]) -> None:
        """Validate raw arguments before SDK coercion and before accessing data."""
        account_id = arguments.get("account_id", "")
        if not isinstance(account_id, str) or not self.policy.permits(tool, account_id):
            self.audit.append(tool=tool, arguments=arguments, decision="denied")
            raise PermissionError("Read policy denied this tool or account")
        allowed = {"account_id"} if tool == "get_account" else {"account_id", "limit"}
        if set(arguments) - allowed:
            self.audit.append(tool=tool, arguments=arguments, decision="invalid_arguments")
            raise ValueError("Unexpected arguments; approval cannot be supplied by a tool caller")
        if tool == "list_transactions":
            limit = arguments.get("limit", 5)
            if type(limit) is not int or not 1 <= limit <= MAX_TRANSACTIONS:
                self.audit.append(tool=tool, arguments=arguments, decision="invalid_arguments")
                raise ValueError(f"limit must be an integer from 1 to {MAX_TRANSACTIONS}")

    def dispatch(self, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """All tool handlers share this policy check before touching data."""
        self.validate_request(tool, arguments)
        account_id = arguments["account_id"]
        if tool == "get_account":
            matches = [r for r in self._rows if r["record_type"] == "account"
                       and r["account_id"] == account_id]
            if not matches:
                self.audit.append(tool=tool, arguments=arguments, decision="not_found")
                raise LookupError("Authorized account is absent from the synthetic fixture")
            fields: tuple[str, ...] = ("account_id", "customer_id", "product", "currency", "current_balance",
                      "as_of", "status", "synthetic")
            output = {key: matches[0][key] for key in fields}
        else:
            limit = arguments.get("limit", 5)
            matches = sorted(
                (r for r in self._rows if r["record_type"] == "transaction"
                 and r["account_id"] == account_id),
                key=lambda r: (r["booked_at"], r["transaction_id"]), reverse=True,
            )
            fields = ("transaction_id", "account_id", "booked_at", "direction", "amount",
                      "currency", "channel", "status", "synthetic")
            output = {"account_id": account_id, "transactions": [
                {key: row[key] for key in fields} for row in matches[:limit]
            ], "returned": min(limit, len(matches)), "total_available": len(matches),
                "truncated": len(matches) > limit}
        self.audit.append(tool=tool, arguments=arguments, decision="allowed")
        return output


def create_server(service: BankingReadService) -> Any:
    """Expose two read-only tools; no caller-controlled identity/approval fields."""
    from mcp.server.mcpserver import MCPServer
    from mcp.server.mcpserver.exceptions import ToolError
    from mcp.types import ToolAnnotations

    class BankingMCPServer(MCPServer):
        async def call_tool(self, name: str, arguments: dict[str, Any], context: Any = None):
            # Pydantic's generated argument model can coerce values or drop extras.
            # The security boundary validates the raw request before that happens.
            try:
                # Unknown tool names also pass this boundary so rejected write
                # attempts have the same durable receipt as rejected reads.
                service.validate_request(name, arguments)
            except (PermissionError, ValueError) as exc:
                raise ToolError(str(exc)) from exc
            return await super().call_tool(name, arguments, context)

    server = BankingMCPServer("Meridian read-only banking")
    annotations = ToolAnnotations(read_only_hint=True, destructive_hint=False,
                                  idempotent_hint=True, open_world_hint=False)

    @server.tool(annotations=annotations)
    def get_account(account_id: str) -> dict[str, Any]:
        """Read an approved synthetic account summary without card or customer PII."""
        return service.dispatch("get_account", {"account_id": account_id})

    @server.tool(annotations=annotations)
    def list_transactions(account_id: str, limit: int = 5) -> dict[str, Any]:
        """Read at most 20 latest synthetic postings for an approved account."""
        return service.dispatch("list_transactions", {"account_id": account_id, "limit": limit})

    return server


async def stdio_exercise(*, account_id: str, audit_dir: Path) -> dict[str, Any]:
    """Run an actual MCP child process and exercise approval and schema boundaries.

    This function is the trusted host. In the teaching fixture it approves one
    known account at startup; that grant is never inferred from model output.
    """
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    artifact_root = (repo_root() / ".artifacts").resolve()
    audit_dir = audit_dir.resolve()
    if not audit_dir.is_relative_to(artifact_root):
        raise ValueError("Audit output must remain under the repository .artifacts directory")
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "fsi_workshop.banking_mcp", "--account", account_id,
              "--audit-dir", str(audit_dir)],
        cwd=str(repo_root()), env={"PYTHONPATH": str(repo_root() / "src")},
    )
    audit_dir.mkdir(parents=True, exist_ok=True)
    # Jupyter's OutStream intentionally has no OS file descriptor. MCP passes
    # errlog to subprocess creation, so its default sys.stderr fails there.
    # Keep a real file open until the transport (including its child) has closed.
    async with AsyncExitStack() as stack:
        errlog = stack.enter_context(
            (audit_dir / f"stderr-{uuid.uuid4().hex}.log").open("x", encoding="utf-8")
        )
        read, write = await stack.enter_async_context(stdio_client(parameters, errlog=errlog))
        async with ClientSession(read, write, read_timeout_seconds=180) as session:
            await session.initialize()
            advertised = await session.list_tools()
            names = {tool.name for tool in advertised.tools}
            if names != READ_TOOLS:
                raise RuntimeError(f"Unexpected MCP tool inventory: {sorted(names)}")
            account = await session.call_tool("get_account", {"account_id": account_id})
            postings = await session.call_tool("list_transactions",
                                              {"account_id": account_id, "limit": 3})
            denied = await session.call_tool("get_account", {"account_id": "MB-ACC-999999"})
            write_denied = await session.call_tool("release_payment", {"account_id": account_id})
            self_approval = await session.call_tool(
                "get_account", {"account_id": account_id, "approved": True})
            oversized = await session.call_tool(
                "list_transactions", {"account_id": account_id, "limit": 21})
            if (account.is_error or postings.is_error or not denied.is_error
                    or not write_denied.is_error or not self_approval.is_error
                    or not oversized.is_error):
                raise RuntimeError("MCP approval/read-only exercise did not produce expected outcomes")

            def unpack(result: Any) -> dict[str, Any]:
                structured = result.structured_content
                if structured:
                    return structured
                text = "".join(item.text for item in result.content if item.type == "text")
                return json.loads(text)

            return {"tools": sorted(names), "account": unpack(account),
                    "postings": unpack(postings), "unapproved_account_denied": denied.is_error,
                    "write_tool_absent": write_denied.is_error,
                    "self_approval_denied": self_approval.is_error,
                    "oversized_query_denied": oversized.is_error}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--account", action="append", default=[], help="Trusted host read grant")
    parser.add_argument("--audit-dir", type=Path,
                        default=repo_root() / ".artifacts" / "nb40")
    args = parser.parse_args(argv)
    artifact_root = (repo_root() / ".artifacts").resolve()
    audit_dir = args.audit_dir.resolve()
    if not audit_dir.is_relative_to(artifact_root):
        parser.error("--audit-dir must be under the repository .artifacts directory")
    audit = AuditChain(audit_dir / f"banking-{uuid.uuid4().hex}.jsonl")
    service = BankingReadService(load_dataset("accounts_transactions"),
                                 ReadPolicy(frozenset(args.account)), audit)
    create_server(service).run(transport="stdio")


if __name__ == "__main__":
    main()

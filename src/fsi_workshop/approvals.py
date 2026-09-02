"""Human approval, maker-checker separation, and audit records.

Every workshop lab that can cause a side effect - releasing a card block, filing a
SAR, adjusting a claim reserve, sending a customer communication - routes through
this module rather than calling the effect directly.

The three controls implemented here are the ones a bank's second line will ask
about by name:

* **Explicit approval.** A tool that mutates anything returns a *request*, not a
  result. Something outside the model must approve it.
* **Maker-checker separation.** The identity that requested an action cannot be
  the identity that approves it. Enforced, not documented.
* **Idempotency.** An approved action carries a stable key so that a retry, a
  duplicated agent turn, or a resumed session cannot double-execute it.

This is an in-memory teaching implementation. A real system persists the ledger
in a durable store with its own access controls; the *shape* is what transfers.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from fsi_workshop.guardrails import redact_pii


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    FAILED = "failed"


class ApprovalError(RuntimeError):
    """Raised when an approval control is violated."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def idempotency_key(action: str, arguments: dict[str, Any]) -> str:
    """Deterministic key for an action and its arguments.

    Same action with the same arguments yields the same key, so a retry is
    recognised as the same intent rather than a new one. Arguments are sorted so
    that dictionary ordering cannot change the key.
    """
    payload = json.dumps({"action": action, "arguments": arguments}, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32]


@dataclass
class ApprovalRequest:
    """A side-effecting action awaiting human sign-off."""

    action: str
    arguments: dict[str, Any]
    requested_by: str
    justification: str
    risk: str = "medium"
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    requested_at: str = field(default_factory=_now)
    status: ApprovalStatus = ApprovalStatus.PENDING
    approved_by: str | None = None
    decided_at: str | None = None
    decision_note: str = ""
    result: Any = None

    @property
    def idempotency_key(self) -> str:
        return idempotency_key(self.action, self.arguments)

    def to_audit(self) -> dict[str, Any]:
        """Audit-safe view. Argument values are redacted before they can be logged."""
        return {
            "request_id": self.request_id,
            "idempotency_key": self.idempotency_key,
            "action": self.action,
            "arguments": {k: redact_pii(str(v)) for k, v in self.arguments.items()},
            "risk": self.risk,
            "requested_by": self.requested_by,
            "requested_at": self.requested_at,
            "justification": redact_pii(self.justification),
            "status": self.status.value,
            "approved_by": self.approved_by,
            "decided_at": self.decided_at,
            "decision_note": self.decision_note,
        }

    def render(self) -> str:
        """Human-readable approval prompt for a reviewer."""
        args = "\n".join(f"    {k}: {v}" for k, v in self.arguments.items())
        return (
            f"APPROVAL REQUIRED  [{self.risk.upper()} RISK]\n"
            f"  action:        {self.action}\n"
            f"  requested by:  {self.requested_by}\n"
            f"  justification: {self.justification}\n"
            f"  arguments:\n{args}\n"
            f"  idempotency:   {self.idempotency_key}"
        )


class ApprovalLedger:
    """Records requests, decisions, and executions for one session.

    Also the idempotency store: an action already executed under a given key is
    not executed again, its recorded result is returned instead.
    """

    def __init__(self, *, allow_self_approval: bool = False) -> None:
        # allow_self_approval exists only so a lab can DEMONSTRATE the control
        # failing. It defaults to False and no lab flips it in a happy path.
        self.allow_self_approval = allow_self_approval
        self._requests: dict[str, ApprovalRequest] = {}
        self._executed: dict[str, Any] = {}
        self._events: list[dict[str, Any]] = []

    # -- request ---------------------------------------------------------

    def request(
        self,
        action: str,
        arguments: dict[str, Any],
        *,
        requested_by: str,
        justification: str,
        risk: str = "medium",
    ) -> ApprovalRequest:
        req = ApprovalRequest(
            action=action,
            arguments=arguments,
            requested_by=requested_by,
            justification=justification,
            risk=risk,
        )
        self._requests[req.request_id] = req
        self._emit("tool.request", req)
        return req

    # -- decide ----------------------------------------------------------

    def approve(self, request_id: str, *, approver: str, note: str = "") -> ApprovalRequest:
        req = self._get(request_id)
        if req.status is not ApprovalStatus.PENDING:
            raise ApprovalError(
                f"Request {request_id} is {req.status.value}, not pending. "
                "A decision cannot be revisited."
            )
        if approver == req.requested_by and not self.allow_self_approval:
            raise ApprovalError(
                f"Maker-checker violation: {approver!r} requested this action and "
                "cannot also approve it. A second identity must review it."
            )
        req.status = ApprovalStatus.APPROVED
        req.approved_by = approver
        req.decided_at = _now()
        req.decision_note = note
        self._emit("tool.approved", req)
        return req

    def reject(self, request_id: str, *, approver: str, note: str = "") -> ApprovalRequest:
        req = self._get(request_id)
        req.status = ApprovalStatus.REJECTED
        req.approved_by = approver
        req.decided_at = _now()
        req.decision_note = note
        self._emit("tool.rejected", req)
        return req

    # -- execute ---------------------------------------------------------

    def execute(self, request_id: str, effect: Callable[..., Any]) -> Any:
        """Run the side effect for an approved request, exactly once."""
        req = self._get(request_id)
        if req.status is not ApprovalStatus.APPROVED:
            raise ApprovalError(
                f"Refusing to execute {req.action!r}: status is {req.status.value}. "
                "Only an approved request may execute."
            )
        key = req.idempotency_key
        if key in self._executed:
            self._emit("tool.deduplicated", req)
            req.status = ApprovalStatus.EXECUTED
            req.result = self._executed[key]
            return req.result
        try:
            result = effect(**req.arguments)
        except Exception as exc:  # noqa: BLE001 - failure must be audited, then re-raised
            req.status = ApprovalStatus.FAILED
            self._emit("tool.failed", req, error=type(exc).__name__)
            raise
        self._executed[key] = result
        req.status = ApprovalStatus.EXECUTED
        req.result = result
        self._emit("tool.executed", req)
        return result

    # -- audit -----------------------------------------------------------

    @property
    def events(self) -> list[dict[str, Any]]:
        return list(self._events)

    def audit_trail(self) -> str:
        return "\n".join(
            f"{e['at']}  {e['event']:<20} {e['action']:<28} {e.get('status', '')}"
            for e in self._events
        )

    def _emit(self, event: str, req: ApprovalRequest, **extra: Any) -> None:
        record = {"at": _now(), "event": event, **req.to_audit(), **extra}
        self._events.append(record)

    def _get(self, request_id: str) -> ApprovalRequest:
        try:
            return self._requests[request_id]
        except KeyError as exc:
            raise ApprovalError(f"Unknown approval request {request_id!r}.") from exc


def console_approver(req: ApprovalRequest, *, approver: str) -> bool:
    """Interactive approver for notebooks and the CLI.

    Blocks until a human types a decision. Deliberately not defaulted to yes on
    an empty input: an operator holding down Enter must not approve a wire.
    """
    print(req.render())
    answer = input(f"  approve as {approver}? [y/N]: ").strip().lower()
    return answer in {"y", "yes"}

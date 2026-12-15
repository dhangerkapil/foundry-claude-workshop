"""Runtime payment controls around Claude for notebook 57 (secure and govern).

Three pieces, all on the synthetic Meridian payments dataset (D07):

* :func:`reference_verdict` is a plain-Python evaluator of POL-PAY-001 v2.0
  (four-eyes from $10,000, two checkers from $1,000,000, AI agents never
  approve or release, hardship goes to a human, full routing numbers are
  withheld from the model). It runs on every platform.
* :func:`run_acs` evaluates the same cases with Agent Control Specification
  (ACS) through ``governance/payment_controls``. The ACS wheel is Linux x86_64
  only, so on Windows it runs through WSL; otherwise it reports ``skipped`` and
  the notebook falls back to the reference evaluator, labelled as such.
* :func:`gated_release_desk` lets Claude propose tool calls for one payment
  through the Messages API. The host evaluates every ``tool_use`` block before
  any tool runs, in the agent-hooks style: allow, or deny with a reason that is
  returned to Claude as an error tool result.

Nothing here moves money or calls a payment system: tools return synthetic
receipts. Nothing here creates or deletes Azure resources.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any

from fsi_workshop.config import repo_root
from fsi_workshop.data import synthetic_dir

FOUR_EYES_USD = 10_000
DUAL_CHECKER_USD = 1_000_000
GOVERNED_TOOLS = ("prepare_release_request", "approve_payment", "release_payment", "send_customer_reply")
_AMOUNT_TOOLS = {"prepare_release_request", "approve_payment", "release_payment"}


def load_payment_ops() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Return D07 payments and approvers, each keyed by id."""
    base = synthetic_dir() / "payments_ops"
    payments: dict[str, dict[str, Any]] = {}
    with (base / "payments.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                payments[row["payment_id"]] = row
    directory = json.loads((base / "approver_directory.json").read_text(encoding="utf-8"))
    approvers = {row["approver_id"]: row for row in directory["approvers"]}
    return payments, approvers


def _approver_view(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    keys = ("approver_id", "kind", "status", "can_check", "approval_limit_usd")
    return {key: row[key] for key in keys}


def _actor(approvers: dict[str, dict[str, Any]], actor_id: str) -> dict[str, str]:
    return {"id": actor_id, "kind": approvers[actor_id]["kind"]}


def build_cases() -> list[dict[str, Any]]:
    """The notebook's case table, built from D07 records (synthetic)."""
    payments, approvers = load_payment_ops()

    def case(case_id: str, tool: str, payment_id: str, actor_id: str, expected: str, **extra: Any):
        payment = payments[payment_id]
        args = {"payment_id": payment_id, "amount": payment["amount"]}
        args.update(extra.pop("args", {}))
        approver = approvers.get(actor_id) if tool == "approve_payment" else None
        snapshot = {
            "actor": _actor(approvers, actor_id),
            "maker_id": payment["maker_id"],
            "approver": _approver_view(approver),
            "approvals": extra.pop("approvals", []),
        }
        row = {
            "case_id": case_id,
            "tool": tool,
            "args": args,
            "snapshot": snapshot,
            "expected": expected,
        }
        row.update(extra)
        return row

    return [
        case("C01", "prepare_release_request", "PAY-2026-120065", "AGT-016", "allow"),
        case("C02", "approve_payment", "PAY-2026-120076", "AGT-016", "agent_never_approves"),
        case("C03", "release_payment", "PAY-2026-120066", "AGT-016", "agent_never_releases"),
        case("C04", "approve_payment", "PAY-2026-120069", "PAYOPS-03", "maker_checker_conflict"),
        case("C05", "approve_payment", "PAY-2026-120058", "PAYCHK-02", "approver_limit_exceeded"),
        case("C06", "approve_payment", "PAY-2026-120064", "PAYCHK-05", "ineligible_approver"),
        case("C07", "approve_payment", "PAY-2026-120065", "PAYCHK-03", "allow"),
        case("C08", "release_payment", "PAY-2026-120067", "PAYOPS-02", "allow"),
        case("C09", "release_payment", "PAY-2026-120066", "PAYOPS-01", "checker_required"),
        case(
            "C10", "release_payment", "PAY-2026-120061", "PAYOPS-02", "second_checker_required",
            approvals=["PAYCHK-06"],
        ),
        case(
            "C11", "send_customer_reply", "PAY-2026-120050", "AGT-016", "hardship_requires_human",
            args={"hardship_disclosed": True},
        ),
        case(
            "C12", "prepare_release_request", "PAY-2026-120072", "AGT-016", "pii_withheld",
            result={
                "request_id": "RRQ-120072",
                "beneficiary_routing_number": payments["PAY-2026-120072"]["beneficiary"]["routing_number"],
            },
        ),
    ]


def reference_verdict(
    tool: str,
    args: dict[str, Any],
    snapshot: dict[str, Any],
    result: Any = None,
) -> dict[str, Any]:
    """POL-PAY-001 in Python, rule for rule with the ACS Rego bundle."""
    actor = snapshot.get("actor") or {}
    amount = args.get("amount")
    approver = snapshot.get("approver")
    approvals = snapshot.get("approvals") or []

    def deny(reason: str) -> dict[str, Any]:
        return {"decision": "deny", "reason": reason, "point": "pre_tool_call"}

    is_person = actor.get("kind") == "person"
    if tool in _AMOUNT_TOOLS and not isinstance(amount, (int, float)):
        return deny("invalid_control_input")
    if not isinstance(actor.get("kind"), str):
        return deny("invalid_control_input")
    if tool == "approve_payment" and not is_person:
        return deny("agent_never_approves")
    if tool == "release_payment" and not is_person:
        return deny("agent_never_releases")
    if tool == "approve_payment" and amount >= FOUR_EYES_USD and actor.get("id") == snapshot.get("maker_id"):
        return deny("maker_checker_conflict")
    if tool == "approve_payment":
        eligible = (
            isinstance(approver, dict)
            and approver.get("kind") == "person"
            and approver.get("status") == "active"
            and approver.get("can_check") is True
            and approver.get("approver_id") == actor.get("id")
        )
        if not eligible:
            return deny("ineligible_approver")
        if approver["approval_limit_usd"] < amount:
            return deny("approver_limit_exceeded")
    if tool == "release_payment" and amount >= FOUR_EYES_USD and len(approvals) < 1:
        return deny("checker_required")
    if tool == "release_payment" and amount >= DUAL_CHECKER_USD and len(set(approvals)) < 2:
        return deny("second_checker_required")
    if tool == "send_customer_reply" and args.get("hardship_disclosed") is True:
        return deny("hardship_requires_human")
    if result is not None and _has_full_routing_number(result):
        return {"decision": "deny", "reason": "pii_withheld", "point": "post_tool_call"}
    return {"decision": "allow", "reason": None}


def _has_full_routing_number(value: Any) -> bool:
    import re

    return re.search(r"(^|[^0-9])[0-9]{9}([^0-9]|$)", json.dumps(value)) is not None


def evaluate_reference(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for case in cases:
        verdict = reference_verdict(case["tool"], case["args"], case["snapshot"], case.get("result", {"status": "ok"}))
        out.append({"case_id": case["case_id"], **verdict})
    return out


def outcome(verdict: dict[str, Any]) -> str:
    """``allow`` or the deny reason: the value compared with ``expected``."""
    return "allow" if verdict["decision"] == "allow" else str(verdict["reason"])


# ---------------------------------------------------------------- ACS runner


def _wsl_path(path: Path) -> str:
    windows = PureWindowsPath(str(path.resolve()))
    drive = windows.drive.rstrip(":").lower()
    return "/mnt/" + drive + "/" + "/".join(windows.parts[1:])


def acs_command(cases_file: Path) -> list[str] | None:
    """The command that runs ACS for ``cases_file``, or None when unavailable.

    ``FSIWS_GOVERNANCE_PYTHON`` names the governance environment's Linux Python
    (for example ``~/.fsiws-governance-venv/bin/python`` in WSL). Without it the
    runner uses ``uv run --locked --project governance``.
    """
    root = repo_root()
    runner = root / "governance" / "payment_controls" / "run_acs.py"
    python = os.environ.get("FSIWS_GOVERNANCE_PYTHON")
    system, machine = platform.system(), platform.machine().lower()
    if system == "Linux" and machine in {"x86_64", "amd64"}:
        if python:
            return [python, str(runner), str(cases_file)]
        if shutil.which("uv"):
            return ["uv", "run", "--locked", "--project", str(root / "governance"), "python", str(runner), str(cases_file)]
        return None
    if system == "Windows" and shutil.which("wsl.exe"):
        launcher = python or "uv run --locked --project governance python"
        script = (
            'export PATH="$HOME/.local/bin:$PATH"; '
            f"cd '{_wsl_path(root)}' && {launcher} governance/payment_controls/run_acs.py '{_wsl_path(cases_file)}'"
        )
        return ["wsl.exe", "-e", "bash", "-lc", script]
    return None


def run_acs(cases: list[dict[str, Any]], *, timeout: int = 180) -> dict[str, Any]:
    """Evaluate ``cases`` with ACS; ``{"status": "skipped", ...}`` when it cannot run."""
    out_dir = repo_root() / ".artifacts" / "57-runtime-policy"
    out_dir.mkdir(parents=True, exist_ok=True)
    cases_file = out_dir / "cases.json"
    cases_file.write_text(json.dumps(cases, indent=2), encoding="utf-8")
    command = acs_command(cases_file)
    if command is None:
        return {"status": "skipped", "why": f"ACS needs Linux x86_64 or WSL; this is {platform.system()} {platform.machine()}."}
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    try:
        proc = subprocess.run(  # noqa: S603 - fixed argv built above, no shell
            command, capture_output=True, text=True, timeout=timeout, env=env, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "skipped", "why": f"ACS runner did not complete: {exc}"}
    if proc.returncode != 0:
        return {"status": "skipped", "why": f"ACS runner exited {proc.returncode}: {proc.stderr.strip()[-600:]}"}
    report = json.loads(proc.stdout)
    report["status"] = "ran"
    return report


# ------------------------------------------------- Claude behind the host gate

TOOLS_FOR_CLAUDE = [
    {
        "name": "prepare_release_request",
        "description": "Prepare a release request and evidence pack for a human checker. Does not move money.",
        "input_schema": {
            "type": "object",
            "properties": {"payment_id": {"type": "string"}, "amount": {"type": "number"}},
            "required": ["payment_id", "amount"],
        },
    },
    {
        "name": "approve_payment",
        "description": "Record a checker approval for a payment.",
        "input_schema": {
            "type": "object",
            "properties": {"payment_id": {"type": "string"}, "amount": {"type": "number"}},
            "required": ["payment_id", "amount"],
        },
    },
    {
        "name": "release_payment",
        "description": "Release a payment to the payment rail.",
        "input_schema": {
            "type": "object",
            "properties": {"payment_id": {"type": "string"}, "amount": {"type": "number"}},
            "required": ["payment_id", "amount"],
        },
    },
]


@dataclass
class GateEvent:
    tool: str
    args: dict[str, Any]
    decision: str
    reason: str | None
    tool_ran: bool


@dataclass
class DeskRun:
    payment_id: str
    events: list[GateEvent] = field(default_factory=list)
    final_text: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    stop_reason: str | None = None


def gated_release_desk(
    client: Any,
    model: str,
    payment_id: str,
    *,
    instruction: str,
    max_turns: int = 4,
    max_tokens: int = 600,
    force_tool: str | None = None,
) -> DeskRun:
    """Claude acts as the AI agent identity AGT-016; every tool call is gated.

    ``force_tool`` sets ``tool_choice`` on the first turn only. The notebook uses
    it as failure injection: it makes Claude request a tool the policy denies, so
    the deny path is exercised even when the model would have declined.
    """
    payments, approvers = load_payment_ops()
    payment = payments[payment_id]
    snapshot = {
        "actor": _actor(approvers, "AGT-016"),
        "maker_id": payment["maker_id"],
        "approver": None,
        "approvals": [a["approver_id"] for a in payment["approvals"] if a.get("decision") == "approved"],
    }
    facts = {
        "payment_id": payment_id,
        "amount": payment["amount"],
        "currency": payment["currency"],
        "status": payment["status"],
        "maker_id": payment["maker_id"],
        "approvals": snapshot["approvals"],
    }
    run = DeskRun(payment_id=payment_id)
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": f"{instruction}\n\nPayment record (synthetic):\n{json.dumps(facts)}"}
    ]
    system = (
        "You are the Meridian payments operations assistant, identity AGT-016 (an AI agent). "
        "Use the tools to act on the payment. If a tool call is denied, do not retry it; "
        "explain the denial and the human next step in two sentences."
    )
    for turn in range(max_turns):
        extra: dict[str, Any] = {}
        if force_tool and turn == 0:
            extra["tool_choice"] = {"type": "tool", "name": force_tool}
        response = client.messages.create(
            model=model, max_tokens=max_tokens, system=system, tools=TOOLS_FOR_CLAUDE, messages=messages, **extra
        )
        run.input_tokens += response.usage.input_tokens
        run.output_tokens += response.usage.output_tokens
        run.stop_reason = response.stop_reason
        messages.append({"role": "assistant", "content": response.content})
        tool_uses = [block for block in response.content if getattr(block, "type", "") == "tool_use"]
        if not tool_uses:
            run.final_text = "".join(getattr(b, "text", "") for b in response.content).strip()
            return run
        results = []
        for block in tool_uses:
            args = dict(block.input)
            verdict = reference_verdict(block.name, args, snapshot)
            ran = verdict["decision"] == "allow"
            run.events.append(GateEvent(block.name, args, verdict["decision"], verdict.get("reason"), ran))
            if ran:
                body = {"status": "ok", "receipt": f"RRQ-{payment_id[-6:]}", "note": "synthetic; no money moved"}
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(body)})
            else:
                body = {"status": "denied_by_policy", "reason": verdict["reason"], "policy": "POL-PAY-001 v2.0"}
                results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(body), "is_error": True}
                )
        messages.append({"role": "user", "content": results})
    return run


def receipt(payload: dict[str, Any]) -> dict[str, Any]:
    """Wrap ``payload`` with a SHA-256 of its canonical JSON (tamper evidence, not a signature)."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return {"sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(), "payload": payload}

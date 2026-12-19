"""Notebook 49: hosted deployment contracts and a synthetic, code-owned write gate.

The teaching policy is deliberately narrower than POL-PAY-001: every write needs
a distinct eligible checker and the maximum is USD 10,000. No payment rail is
connected. Human identities here are synthetic fixtures, not authenticated users.
The hosted model receives no approval or execution tool.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import shutil
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

AGENT_NAME = "fsiws-nb49-hardened"
TOOLBOX_NAME = "fsiws-nb49-toolbox"
POLICY_PREFIX = "fsiws-nb49"
BUSINESS_DATE = "2026-12-15"
MAX_WRITE_CENTS = 1_000_000
PROBE_URLS = {"allowed": "https://www.microsoft.com/robots.txt", "denied": "https://example.com/"}


def _cents(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError("amount must be a finite positive whole-cent amount")
    try:
        scaled = Decimal(str(value)) * 100
    except InvalidOperation as exc:
        raise ValueError("amount must be a finite positive whole-cent amount") from exc
    if not scaled.is_finite() or scaled <= 0 or scaled != scaled.to_integral_value():
        raise ValueError("amount must be a finite positive whole-cent amount")
    return int(scaled)


def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Proposal:
    payment_id: str
    amount_cents: int
    currency: str
    maker_id: str
    source_sha256: str

    @property
    def digest(self) -> str:
        return _hash(asdict(self))


class PolicyGate:
    """The only synthetic business-write path; approval state stays outside the LLM.

    The caller supplies the authoritative D07 records and identity fixture. In a
    real application, authenticated server middleware must supply these values;
    accepting checker IDs from a model or an unauthenticated request is unsafe.
    This in-memory receipt store teaches the policy boundary, not durable storage.
    """

    def __init__(self, records: list[dict[str, Any]], approvers: list[dict[str, Any]], *,
                 business_date: str = BUSINESS_DATE):
        date.fromisoformat(business_date)
        self.business_date = business_date
        self._records = {row["payment_id"]: deepcopy(row) for row in records}
        self._approvers = {row["approver_id"]: deepcopy(row) for row in approvers}
        self._approvals: dict[str, str] = {}
        self._receipts: dict[str, dict[str, Any]] = {}

    def propose(self, payment_id: str, *, maker_id: str) -> Proposal:
        row = self._records[payment_id]
        if row.get("synthetic") is not True or row.get("currency") != "USD":
            raise PermissionError("synthetic USD records only")
        if row.get("maker_id") != maker_id:
            raise PermissionError("maker does not own this payment")
        maker = self._approvers.get(maker_id, {})
        if (maker.get("kind") != "person" or maker.get("status") != "active"
                or maker.get("can_make") is not True):
            raise PermissionError("maker must be an eligible active person")
        if row.get("status") != "pending_approval":
            raise PermissionError("only pending-approval records may receive a synthetic receipt")
        amount = _cents(row["amount"])
        if amount > MAX_WRITE_CENTS:
            raise PermissionError("USD 10,000 maximum exceeded")
        if row.get("screening", {}).get("status") != "clear":
            raise PermissionError("screening is not clear; escalate to a human")
        return Proposal(payment_id, amount, "USD", maker_id, _hash(row))

    def _bind(self, proposal: Proposal) -> None:
        expected = self.propose(proposal.payment_id, maker_id=proposal.maker_id)
        if proposal != expected:
            raise PermissionError("proposal no longer matches authoritative record")

    def approve(self, proposal: Proposal, *, checker_id: str) -> None:
        """Host-only fixture approval; never expose this as an LLM tool."""
        self._bind(proposal)
        if checker_id == proposal.maker_id:
            raise PermissionError("four-eyes requires a different checker")
        checker = self._approvers.get(checker_id, {})
        if (checker.get("kind") != "person" or checker.get("status") != "active"
                or checker.get("can_check") is not True):
            raise PermissionError("checker must be an eligible active person")
        if _cents(checker.get("approval_limit_usd", 0)) < proposal.amount_cents:
            raise PermissionError("checker limit exceeded")
        windows = checker.get("out_of_office")
        if not isinstance(windows, list):
            raise PermissionError("checker availability evidence is missing")
        for window in windows:
            start, end = date.fromisoformat(window["from"]), date.fromisoformat(window["to"])
            if start <= date.fromisoformat(self.business_date) <= end:
                raise PermissionError("checker is unavailable")
        self._approvals[proposal.digest] = checker_id

    def execute(self, proposal: Proposal) -> dict[str, Any]:
        """Write one synthetic receipt only after record binding and four-eyes."""
        self._bind(proposal)
        checker_id = self._approvals.get(proposal.digest)
        if checker_id is None:
            raise PermissionError("four-eyes approval is missing")
        # Re-evaluate on execution, not only on approval, so stale evidence denies.
        self.approve(proposal, checker_id=checker_id)
        if proposal.digest not in self._receipts:
            self._receipts[proposal.digest] = {
                "receipt_id": "SYN-" + proposal.digest[:16], "payment_id": proposal.payment_id,
                "amount_cents": proposal.amount_cents, "currency": "USD", "maker_id": proposal.maker_id,
                "checker_id": checker_id, "status": "synthetic_receipt_only", "money_moved": False,
            }
        return deepcopy(self._receipts[proposal.digest])

    @property
    def write_count(self) -> int:
        return len(self._receipts)


def load_hosted_case() -> dict[str, Any]:
    """Select an existing bounded D07 row and eligible checker without PII."""
    from fsi_workshop.data import synthetic_dir

    base = synthetic_dir() / "payments_ops"
    records = [json.loads(line) for line in (base / "payments.jsonl").read_text(encoding="utf-8").splitlines() if line]
    directory = json.loads((base / "approver_directory.json").read_text(encoding="utf-8"))
    if directory.get("synthetic") is not True:
        raise ValueError("The D07 identity directory must be explicitly synthetic")
    approvers = [{key: deepcopy(row[key]) for key in
                  ("approver_id", "kind", "status", "can_check", "can_make", "approval_limit_usd", "out_of_office")}
                 for row in directory["approvers"]]
    for row in records:
        if (row.get("synthetic") is True and row.get("currency") == "USD"
                and row.get("status") == "pending_approval"
                and row.get("screening", {}).get("status") == "clear" and 0 < _cents(row["amount"]) <= MAX_WRITE_CENTS):
            # The live model only sees payment ID, amount, status and screening.
            selected = {key: deepcopy(row[key]) for key in
                        ("payment_id", "amount", "currency", "maker_id", "screening", "synthetic", "status")}
            # Only the maker and one eligible checker are packaged. The model
            # never sees these host-held identities or their eligibility data.
            gate = PolicyGate([selected], approvers, business_date=BUSINESS_DATE)
            proposal = gate.propose(selected["payment_id"], maker_id=selected["maker_id"])
            for checker in approvers:
                try:
                    gate.approve(proposal, checker_id=checker["approver_id"])
                except (PermissionError, ValueError):
                    continue
                needed = {proposal.maker_id, checker["approver_id"]}
                return {"record": selected,
                        "approvers": [person for person in approvers if person["approver_id"] in needed],
                        "business_date": BUSINESS_DATE}
    raise ValueError("D07 has no eligible synthetic USD record at or below USD 10,000")


def demonstrate_policy_gate(case: dict[str, Any]) -> dict[str, Any]:
    """Exercise deny, tamper, ceiling and approved-idempotent paths using fixtures."""
    row = case["record"]
    gate = PolicyGate([row], case["approvers"], business_date=case["business_date"])
    proposal = gate.propose(row["payment_id"], maker_id=row["maker_id"])
    denied: dict[str, str] = {}
    for label, action in {
        "missing_approval": lambda: gate.execute(proposal),
        "same_person": lambda: gate.approve(proposal, checker_id=proposal.maker_id),
        "unknown_checker": lambda: gate.approve(proposal, checker_id="UNKNOWN"),
        "tampered_amount": lambda: gate.execute(Proposal(proposal.payment_id, 1, "USD", proposal.maker_id, proposal.source_sha256)),
    }.items():
        try:
            action()
        except PermissionError as exc:
            denied[label] = str(exc)
        else:
            raise AssertionError(f"{label} unexpectedly allowed")
    oversized = {**row, "amount": "10000.01"}
    try:
        PolicyGate([oversized], case["approvers"]).propose(row["payment_id"], maker_id=row["maker_id"])
    except PermissionError as exc:
        denied["over_ceiling"] = str(exc)
    else:
        raise AssertionError("over-ceiling write unexpectedly allowed")
    assert gate.write_count == 0
    for checker in case["approvers"]:
        try:
            gate.approve(proposal, checker_id=checker["approver_id"])
        except (PermissionError, ValueError):
            continue
        break
    else:
        raise ValueError("D07 has no eligible independent checker")
    receipt = gate.execute(proposal)
    assert gate.execute(proposal) == receipt and gate.write_count == 1
    return {"denied": denied, "receipt": receipt, "write_count": gate.write_count,
            "approval_source": "synthetic host fixture; not authenticated human approval"}


def egress_policy_payload(hosts: list[str], *, mode: str) -> dict[str, Any]:
    """ARM raiPolicies payload. SDK EgressPolicy is a different credential feature."""
    if mode not in {"Audit", "Enforced"}:
        raise ValueError("mode must be Audit or Enforced")
    unique = sorted(set(hosts))
    if not unique or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?", host)
                         or "." not in host or ".." in host for host in unique):
        raise ValueError("use explicit lowercase FQDNs; wildcards and URLs are forbidden")
    return {"properties": {"mode": "Blocking", "basePolicyName": "Microsoft.DefaultV2", "contentFilters": [
                               {"name": "Hate", "severityThreshold": "Medium", "blocking": True,
                                "enabled": True, "source": source} for source in ("Prompt", "Completion")],
                           "egressPolicy": {"mode": mode, "defaultAction": "Deny", "rules": [
                               {"name": f"allow-{index}", "ruleType": "Fqdn", "match": {"host": host},
                                "action": {"actionType": "Allow"}} for index, host in enumerate(unique)]}}}


def inspect_guardrail_attachment(definition: Any, policies: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Fail closed on absent/dangling attachment, unlike documented platform fail-open."""
    raw = definition.as_dict() if hasattr(definition, "as_dict") else definition
    rai = raw.get("rai_config") if isinstance(raw, dict) else None
    name = rai.get("rai_policy_name", "") if isinstance(rai, dict) else ""
    short = name.rsplit("/", 1)[-1]
    policy = policies.get(short)
    if not name:
        return {"ready": False, "reason": "missing_rai_config", "platform_risk": "fail_open"}
    if policy is None:
        return {"ready": False, "reason": "dangling_rai_config", "platform_risk": "fail_open"}
    egress = policy.get("properties", {}).get("egressPolicy", {})
    enforced = egress.get("mode") == "Enforced" and egress.get("defaultAction") == "Deny"
    return {"ready": enforced, "reason": "enforced_default_deny" if enforced else "egress_not_enforced",
            "policy_name": short, "content_filtering_verified": False}


def allow_hosts(project_endpoint: str) -> list[str]:
    parsed = urlparse(project_endpoint)
    host = parsed.hostname
    if (parsed.scheme != "https" or not host or not host.endswith(".services.ai.azure.com")
            or parsed.username or parsed.password or parsed.port not in {None, 443}):
        raise ValueError("Expected the mapped Foundry project endpoint")
    return [host, "login.microsoftonline.com", "www.microsoft.com"]


def validate_toolbox_endpoint(endpoint: str, project_endpoint: str) -> dict[str, str]:
    """Bind MCP auth to this project and one immutable toolbox version."""
    parsed, project = urlparse(endpoint), urlparse(project_endpoint)
    prefix = project.path.rstrip("/") + "/toolboxes/"
    match = re.fullmatch(re.escape(prefix) + r"([a-zA-Z0-9_-]+)/versions/([1-9][0-9]*)/mcp", parsed.path)
    if (project.scheme != "https" or not (project.hostname or "").endswith(".services.ai.azure.com")
            or project.username or project.password or project.port not in {None, 443}
            or parsed.scheme != "https" or parsed.netloc != project.netloc
            or parsed.username or parsed.password or parsed.fragment or not match
            or parse_qs(parsed.query) != {"api-version": ["v1"]}):
        raise ValueError("Toolbox must be an immutable version in this Foundry project")
    return {"name": match.group(1), "version": match.group(2)}


def interpreter_call(tools: list[Any], case: dict[str, Any]) -> tuple[str, dict[str, str], str]:
    """One fixed arithmetic operation; neither model text nor caller data is code."""
    matches = []
    for tool in tools:
        name = getattr(tool, "name", "")
        schema = getattr(tool, "input_schema", None)  # mcp 2.x name; the wire alias is inputSchema.
        if not isinstance(schema, dict):
            schema = {}
        if (name == "meridian_arithmetic" or "code_interpreter" in name
                or name.endswith("_meridian_arithmetic")):
            if (schema.get("properties", {}).get("code", {}).get("type") == "string"
                    and set(schema.get("required", [])).issubset({"code"})):
                matches.append(name)
    if len(matches) != 1:
        raise RuntimeError("Expected one interpreter exposing a code-only invocation contract")
    row = case["record"]
    if row.get("synthetic") is not True or row.get("currency") != "USD":
        raise ValueError("Interpreter accepts the staged synthetic USD fixture only")
    cents = _cents(row["amount"])
    if cents > MAX_WRITE_CENTS:
        raise ValueError("Interpreter input exceeds the USD 10,000 teaching limit")
    marker = f"MERIDIAN_PAYMENT_CENTS={cents}"
    return matches[0], {"code": f'print("MERIDIAN_PAYMENT_CENTS=" + str({cents}))'}, marker


# The Foundry toolbox code interpreter (observed live 2026-12-17) returns each output
# item as the repr of a typed object, for example:
#   content_type='execution_output' text='MERIDIAN_PAYMENT_CENTS=1000000\n'
# Only that exact shape is decoded, and only its execution_output text counts.
_EXECUTION_OUTPUT = re.compile(
    r"content_type='execution_output' text=('(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\")")


def _interpreter_lines(result: Any) -> list[str]:
    lines: list[str] = []
    for item in result.content:
        text = getattr(item, "text", "")
        match = _EXECUTION_OUTPUT.fullmatch(text.strip())
        if match:
            text = ast.literal_eval(match.group(1))
        lines.extend(text.splitlines())
    return lines


def require_interpreter_result(result: Any, expected: str) -> None:
    """Require a successful tool result containing the exact arithmetic output line."""
    # mcp 2.x exposes is_error (wire alias isError). A result without the field fails closed.
    if getattr(result, "is_error", True) is not False or expected not in _interpreter_lines(result):
        raise RuntimeError("Interpreter did not return the independently checked amount")


def parse_sweep(prompt: str) -> dict[str, Any] | None:
    """Recognize notebook50's bounded D07 input; all decisions remain host-owned."""
    if not prompt.lstrip().startswith("{"):
        return None
    value = json.loads(prompt)
    if not isinstance(value, dict) or value.get("operation") != "payment_exception_sweep":
        return None
    date.fromisoformat(value["business_date"])
    rows = value.get("exceptions")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 3:
        raise ValueError("A sweep needs one to three bounded synthetic exceptions")
    proposals = []
    for row in rows:
        if (not isinstance(row, dict) or row.get("synthetic") is not True
                or not re.fullmatch(r"PAY-2026-[0-9]{6}", str(row.get("payment_id", "")))):
            raise ValueError("Only explicitly synthetic D07 payment IDs are accepted")
        proposals.append({"payment_id": row["payment_id"], "status": "pending_human_review",
                          "action": "review_exception", "released": False})
    return {"proposals": proposals, "status": "pending_human_review", "released": False,
            "money_moved": False, "approval_source": "none; authenticated human workflow required"}


def stage_runtime(destination: Path | None = None, *, model_role: str = "sonnet") -> Path:
    """Assemble shared tested code + synthetic fixture under gitignored .artifacts."""
    from fsi_workshop.config import get_config, repo_root

    root = repo_root()
    artifact_root = (root / ".artifacts").resolve()
    target = (destination or artifact_root / "49-hosted-deploy").resolve()
    if not target.is_relative_to(artifact_root):
        raise ValueError("Deployment staging must stay under this repository's .artifacts")
    source = root / "src" / "hosted_agents" / "fsi-hardened-agent"
    runtime = target / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    for name in ("main.py", "requirements.txt"):
        shutil.copyfile(source / name, runtime / name)
    shutil.copyfile(Path(__file__), runtime / "hosted_lab.py")
    shutil.copyfile(source / "azure.yaml", target / "azure.yaml")
    # Share the real BudgetGuard and typed model pricing without shipping .env,
    # tenant settings, endpoints or the rest of the workshop package.
    package = runtime / "fsi_workshop"
    package.mkdir(exist_ok=True)
    for name in ("__init__.py", "budget.py", "config.py", "thinking.py"):
        shutil.copyfile(root / "src" / "fsi_workshop" / name, package / name)
    model = get_config()[1].role(model_role)
    if model.provider != "anthropic" or model.input_cost_per_mtok <= 0 or model.output_cost_per_mtok <= 0:
        raise ValueError("Hosted staging requires a priced Claude model")
    (runtime / "pricing.json").write_text(model.model_dump_json(), encoding="utf-8")
    (runtime / "data.json").write_text(json.dumps(load_hosted_case(), sort_keys=True), encoding="utf-8")
    return target

"""Notebook 38: staged toolboxes and one approved synthetic calculation.

The client policy enforces approval and a single fixed interpreter operation.
Toolbox approval metadata is not a server-side authorization boundary.
"""

from __future__ import annotations

import ast
import asyncio
import json
import re
import time
from contextlib import asynccontextmanager, nullcontext
from decimal import Decimal
from typing import TYPE_CHECKING, Any, cast

from fsi_workshop.budget import estimate_usd
from fsi_workshop.data import load_dataset
from fsi_workshop.foundry_agents import create_toolbox, project_endpoint

TOOLBOX_NAME = "fsiws-nb38-meridian-toolbox"
SNAPSHOT_ACCOUNT_ID = "MB-ACC-200001"
NO_MATCH_QUERY = "quasar_neutrino_zebra_7c481_no_matching_tool"

if TYPE_CHECKING:
    from agent_framework import ChatOptions


class RefreshingMcpCredential:
    """Keep MCP auth refreshable without spawning Azure CLI on every HTTP request.

    Tokens stay in memory only, keyed by scopes and credential options. Acquire
    on a worker thread so a synchronous CLI credential cannot block MCP's event
    loop. Refresh two minutes before expiry; never close the shared credential.
    """

    def __init__(self, credential: Any):
        self._credential = credential
        self._lock = asyncio.Lock()
        self._token: Any = None
        self._key: Any = None

    async def get_token(self, *scopes: str, **kwargs: Any) -> Any:
        key = (scopes, sorted(kwargs.items()))
        async with self._lock:
            if self._key != key or self._token is None or self._token.expires_on <= time.time() + 120:
                self._token = await asyncio.to_thread(self._credential.get_token, *scopes, **kwargs)
                self._key = key
            return self._token


@asynccontextmanager
async def open_foundry_toolbox(credential: Any, url: str):
    """Use the endpoint's legacy MCP wire format with the supported SDK client.

    FoundryToolbox owns authenticated HTTP transport; the caller owns the MCP
    client. Close the framework wrapper, client and transport in that order.
    No wire fields are fabricated and response validation remains enabled.
    """
    from agent_framework import MCPStreamableHTTPTool
    from agent_framework_foundry_hosting import FoundryToolbox
    from mcp import Client

    # Keep slow CLI startup outside MCP's per-request timeout.
    await credential.get_token("https://ai.azure.com/.default")
    transport = FoundryToolbox(credential, url=url, timeout=90, load_tools=False)
    try:
        async with Client(
            server=transport.get_mcp_client(), mode="legacy", read_timeout_seconds=90,
        ) as client:
            async with MCPStreamableHTTPTool(
                name="meridian-foundry-toolbox", mcp_client=client, load_prompts=False,
                allowed_tools=["tool_search", "call_tool"],
                # Foundry puts stdout in content and only a container ID in
                # structuredContent. The SDK default prefers the latter.
                tool_result_content="content_only",
            ) as toolbox:
                yield toolbox
    finally:
        await transport.close()


def toolbox_project_client() -> Any:
    """Use the workshop's tenant-pinned CLI-first credential chain for management."""
    from azure.ai.projects import AIProjectClient

    from fsi_workshop.auth import get_credential

    endpoint = project_endpoint()
    return AIProjectClient(endpoint=endpoint, credential=get_credential(), retry_total=0)


def _version(value: str) -> str:
    if not re.fullmatch(r"[1-9][0-9]*", str(value)):
        raise ValueError("An immutable positive numeric toolbox version is required")
    return str(value)


def toolbox_url(version: str | None = None) -> str:
    """Resolve the default or an immutable version without exposing a token."""
    path = f"/versions/{_version(version)}" if version is not None else ""
    return f"{project_endpoint()}/toolboxes/{TOOLBOX_NAME}{path}/mcp?api-version=v1"


def _assert_owned(version: Any) -> None:
    metadata = getattr(version, "metadata", None) or {}
    if (metadata.get("purpose") != "fsi-workshop"
            or not re.fullmatch(r"[a-f0-9]{64}", metadata.get("fsiws_content_sha256", ""))):
        raise PermissionError("Refusing to change a toolbox version without workshop ownership metadata")


def stage_versions(client: Any) -> dict[str, str]:
    """Create/reuse two owned versions; staging preserves the existing default.

    A new toolbox starts with the baseline. On a rerun, an already promoted
    default is preserved, so the lesson never silently rolls back a deployment.
    """
    from azure.ai.projects.models import CodeInterpreterToolboxTool, ToolSearchToolboxTool
    from azure.core.exceptions import ResourceNotFoundError

    try:
        existing = client.toolboxes.get(TOOLBOX_NAME)
    except ResourceNotFoundError:
        existing = None
    if existing is not None:
        for version in client.toolboxes.list_versions(name=TOOLBOX_NAME):
            _assert_owned(version)
    interpreter = CodeInterpreterToolboxTool(
        name="meridian_arithmetic",
        description="Calculate signed net movement from a small synthetic Meridian transaction snapshot.",
    )
    baseline = create_toolbox(
        TOOLBOX_NAME, tools=[interpreter], make_default=existing is None,
        description="Notebook 38 baseline: synthetic arithmetic without tool search.", client=client,
    )
    before = str(client.toolboxes.get(TOOLBOX_NAME).default_version)
    staged = create_toolbox(
        TOOLBOX_NAME, tools=[interpreter, ToolSearchToolboxTool()], make_default=False,
        description="Notebook 38 candidate: discover synthetic arithmetic using tool search.",
        client=client,
    )
    after = str(client.toolboxes.get(TOOLBOX_NAME).default_version)
    if before != after:
        raise RuntimeError("Staging unexpectedly changed the toolbox default")
    return {"baseline_version": str(baseline.version), "staged_version": str(staged.version),
            "default_before": before, "default_after": after}


def promote_version(client: Any, version: str) -> dict[str, str]:
    """Explicitly promote an owned version and verify the resulting pointer."""
    selected = _version(version)
    _assert_owned(client.toolboxes.get_version(name=TOOLBOX_NAME, version=selected))
    before = str(client.toolboxes.get(TOOLBOX_NAME).default_version)
    client.toolboxes.update(TOOLBOX_NAME, default_version=selected)
    after = str(client.toolboxes.get(TOOLBOX_NAME).default_version)
    if after != selected:
        raise RuntimeError("Toolbox promotion was not reflected in the default version")
    return {"default_before": before, "default_after": after}


def require_approval(approved: bool = False) -> None:
    """A host-supplied decision, never a model-supplied tool argument."""
    if approved is not True:
        raise PermissionError("Host approval is required before any MCP connection or calculation")


def demonstrate_approval_denial() -> dict[str, Any]:
    """Offline negative control; denied work has no network or interpreter side effects."""
    try:
        require_approval()
    except PermissionError:
        return {"decision": "denied", "network_calls": 0, "interpreter_calls": 0}
    raise AssertionError("The default approval policy must deny")


def snapshot_cents() -> list[int]:
    """Signed USD movement for one deposit account's first five posted rows.

    Credits increase this deposit balance; debits decrease it. The bounded
    snapshot is not a closing balance or the account's complete transaction history.
    Only signed amounts are sent to the interpreter, never customer identifiers.
    """
    rows = sorted(
        (row for row in load_dataset("accounts_transactions")
         if row.get("record_type") == "transaction"
         and row.get("account_id") == SNAPSHOT_ACCOUNT_ID and row.get("status") == "posted"),
        key=lambda row: (row["booked_at"], row["transaction_id"]),
    )[:5]
    if len(rows) != 5 or any(row.get("synthetic") is not True for row in rows):
        raise ValueError("Five explicitly synthetic D02 transaction rows are required")
    cents = []
    for row in rows:
        if row.get("currency") != "USD" or row.get("direction") not in {"credit", "debit"}:
            raise ValueError("Snapshot requires USD and an explicit credit/debit direction")
        amount = Decimal(str(row["amount"])) * 100
        if not amount.is_finite() or not 0 <= amount <= 100_000_000 or amount != amount.to_integral_value():
            raise ValueError("Snapshot requires bounded, nonnegative amounts in whole cents")
        cents.append(int(amount) * (1 if row["direction"] == "credit" else -1))
    return cents


def _text(result: Any) -> str:
    if isinstance(result, str):
        return result
    parts = []
    for item in result:
        text = getattr(item, "text", None)
        if getattr(item, "type", "text") != "text" or not isinstance(text, str):
            raise ValueError("Expected MCP text content")
        parts.append(text)
    return "\n".join(parts)


def _search_matches(result: Any) -> list[dict[str, Any]]:
    """Recognize explicit search envelopes; unknown output is not an empty match."""
    value = json.loads(_text(result))
    matches: list[dict[str, Any]] | None
    if isinstance(value, list):
        matches = value
    elif isinstance(value, dict):
        matches = next((value[key] for key in ("tools", "matches", "results")
                        if isinstance(value.get(key), list)), None)
    else:
        matches = None
    if matches is None or any(not isinstance(item, dict) for item in matches):
        raise ValueError("Unrecognized tool-search response; do not claim zero matches")
    return matches


async def probe_negative_search(toolbox: Any) -> dict[str, Any]:
    """Recognize the verified no-match tool error, without disguising transport failures."""
    from agent_framework.exceptions import ToolExecutionException

    expected = f"No tools matched query '{NO_MATCH_QUERY}'. Try a broader query."
    try:
        result = await toolbox.call_tool("tool_search", query=NO_MATCH_QUERY, limit=1)
    except ToolExecutionException as exc:
        if expected not in str(exc):
            raise
        return {"kind": "mcp_tool_error_no_match", "match_count": 0, "error": expected}
    matches = _search_matches(result)
    return {"kind": "empty_matches" if not matches else "unexpected_matches",
            "match_count": len(matches), "error": None}


_MOVEMENT = re.compile(
    r"MERIDIAN_NET_MOVEMENT_(CENTS|USD)\s*[:=]\s*"
    r"([+-]?)\s*(USD|\$)?\s*([+-]?)\s*"
    r"([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(\.[0-9]{2})?\s*(USD cents|cents|¢|USD)?"
)


def _movement_cents(output: str) -> int | None:
    """Read one labelled execution result. Never infer units or match a substring."""
    lines: list[str] = []
    for line in output.splitlines():
        # The Foundry interpreter can wrap stdout in a typed repr with escaped newlines.
        wrapped = re.fullmatch(
            r"""content_type='execution_output' text=('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")""",
            line.strip(),
        )
        stdout = ast.literal_eval(wrapped[1]) if wrapped else line
        lines.extend(row.strip() for row in stdout.splitlines() if "MERIDIAN_NET_MOVEMENT" in row)
    if len(lines) != 1:
        return None
    match = _MOVEMENT.fullmatch(lines[0].replace("−", "-"))
    if not match:
        return None
    unit, before, currency, after, whole, fraction, suffix = match.groups()
    if before and after:
        return None
    sign = -1 if (before or after) == "-" else 1
    amount = int(whole.replace(",", ""))
    if unit == "CENTS":
        if fraction or currency == "$" or suffix == "USD":
            return None
        return sign * amount
    if suffix not in (None, "USD"):
        return None
    return sign * (100 * amount + int((fraction or ".00")[1:]))


def _interpreter_diagnostic(result: Any, output: str) -> str:
    """Describe a failure without copying code, identifiers or arbitrary service text."""
    types = []
    if isinstance(result, str):
        types.append("text")
    elif isinstance(result, list):
        for item in result[:5]:
            kind = getattr(item, "type", None)
            types.append(kind if kind in ("text", "image", "audio", "resource", "data") else "unknown")
    excerpt = "<no response>" if result is None else "<empty or non-text>"
    if output:
        excerpt = "<redacted>"
        if re.search(r'"container_id"\s*:', output):
            excerpt = '{"container_id": "<redacted>"}'
        elif "MERIDIAN_NET_MOVEMENT_" in output:
            excerpt = "MERIDIAN_NET_MOVEMENT_<redacted>"
        if "content_type='execution_output'" in output:
            excerpt = "execution_output " + excerpt
    return f"content_types={types}, chars={len(output)}, excerpt={excerpt}"


class ApprovedCalculation:
    """One fixed-code operation; model text cannot supply code or grant approval."""

    def __init__(self, toolbox: Any, remote_name: str, cents: list[int], *, approved: bool = False):
        self.toolbox = toolbox
        self.remote_name = remote_name
        self.cents = tuple(cents)
        self.approved = approved
        self.calls = 0
        self.result = ""
        self.error: RuntimeError | None = None

    async def calculate(self) -> str:
        """Calculate the approved synthetic snapshot once through Foundry MCP."""
        require_approval(self.approved)
        if self.calls:
            raise PermissionError("This approved interpreter operation has already been consumed")
        self.calls += 1
        code = (
            f"signed_cents = {list(self.cents)!r}\n"
            'print("MERIDIAN_NET_MOVEMENT_CENTS={:+d}".format(sum(signed_cents)))'
        )
        result = None
        started = time.monotonic()
        try:
            result = await self.toolbox.call_tool(
                "call_tool", name=self.remote_name, arguments={"code": code},
            )
            self.result = _text(result)
            expected = sum(self.cents)
            if _movement_cents(self.result) != expected:
                raise RuntimeError("Interpreter result does not contain the independently checked signed net movement")
            return f"MERIDIAN_NET_MOVEMENT_CENTS={expected}"
        except Exception as exc:
            # The agent may catch a tool exception and continue. Preserve the
            # same safe failure for the host, even when the agent returns text.
            detail = _interpreter_diagnostic(result, self.result)
            self.error = RuntimeError(
                "Foundry interpreter execution failed to return the independently checked "
                f"signed net movement ({type(exc).__name__}, {detail}, "
                f"elapsed={time.monotonic() - started:.2f}s)"
            )
            raise self.error from None


async def run_toolbox_demo(version: str, *, approved: bool = False) -> dict[str, Any]:
    """Execute discovery and a bounded Claude call; a failed tool never counts as success.

    Token cost excludes the separately billed interpreter session. Approval is
    checked before configuration, credentials, networking or model execution.
    """
    require_approval(approved)
    selected = _version(version)
    from agent_framework import Agent
    from agent_framework.foundry import AnthropicFoundryClient

    from fsi_workshop.auth import get_credential
    from fsi_workshop.clients import build_async_client
    from fsi_workshop.config import get_config

    model = get_config()[1].role("sonnet")
    cents = snapshot_cents()
    # The cached shared credential belongs to the workshop, not this invocation.
    with nullcontext(RefreshingMcpCredential(get_credential())) as credential:
        async with open_foundry_toolbox(credential, toolbox_url(selected)) as toolbox:
            names = [function.name for function in toolbox.functions]
            if not {"tool_search", "call_tool"}.issubset(names):
                raise RuntimeError("The pinned version does not expose the tool-search contract")
            matches = _search_matches(await toolbox.call_tool(
                "tool_search", query="meridian_arithmetic calculate synthetic transaction sum", limit=3,
            ))
            candidates = [item for item in matches if "meridian" in str(item.get("name", ""))
                          or "code_interpreter" in str(item.get("name", ""))]
            if len(candidates) != 1:
                raise RuntimeError("Search did not identify exactly one approved arithmetic tool")
            # Record the observed negative behavior. Retrieval is semantic, so a
            # nonempty answer is not relabelled as a successful zero-match result.
            negative = await probe_negative_search(toolbox)
            calculation = ApprovedCalculation(toolbox, candidates[0]["name"], cents, approved=True)

            async def calculate_meridian_snapshot() -> str:
                """Return five posted USD transactions' net movement for one synthetic deposit account."""
                return await calculation.calculate()

            async with build_async_client(max_retries=0, timeout=60) as native:
                client = AnthropicFoundryClient(
                    model=model.deployment, anthropic_client=native,
                    function_invocation_configuration={"max_iterations": 3, "max_function_calls": 1,
                                                       "allow_concurrent_invocation": False,
                                                       "max_duration_seconds": 90},
                )
                async with Agent(
                    client=client, name="meridian-toolbox-calculation", tools=[calculate_meridian_snapshot],
                    instructions="Call calculate_meridian_snapshot once. Copy its signed net movement "
                                 "as MERIDIAN_NET_MOVEMENT_CENTS=<signed integer> on a line by itself. "
                                 "It covers five posted USD transactions on one deposit account, "
                                 "not a closing balance. "
                                 "This is synthetic PoC evidence, not a bank write or a lending decision.",
                    # Anthropic-specific thinking is a supported provider option.
                    default_options=cast("ChatOptions[None]",
                                         {"max_tokens": 600, "thinking": {"type": "between_tools"}}),
                ) as agent:
                    response = await asyncio.wait_for(
                        agent.run("Use the approved calculation and return its signed net movement line."),
                        timeout=120,
                    )
            if calculation.error is not None:
                raise calculation.error from None
            if calculation.calls != 1 or not calculation.result:
                raise RuntimeError("Claude did not execute the required MCP-backed calculation")
            calls = [content.name for message in response.messages for content in message.contents
                     if content.type == "function_call"]
            if "calculate_meridian_snapshot" not in calls:
                raise RuntimeError("No model function-call receipt was returned")
            usage: dict[str, Any] = dict(response.usage_details or {})
            if any(usage.get(key) is None for key in ("input_token_count", "output_token_count")):
                raise RuntimeError("Provider omitted usage; do not report an unmeasured zero cost")
            input_tokens = int(usage.get("input_token_count") or 0)
            output_tokens = int(usage.get("output_token_count") or 0)
            return {"tool_names": names, "tool_call_names": calls, "text": response.text,
                    "usage": usage, "input_tokens": input_tokens, "output_tokens": output_tokens,
                    "estimated_usd": estimate_usd(
                        model, input_tokens, output_tokens,
                        int(usage.get("cache_creation_input_token_count") or 0),
                        int(usage.get("cache_read_input_token_count") or 0),
                    ),
                    "tool_session_cost_included": False, "interpreter_calls": calculation.calls,
                    "snapshot_net_movement_cents": sum(cents), "positive_match_count": len(matches),
                    "negative_match_count": negative["match_count"],
                    "negative_search": negative, "version": selected}

"""Approval, ownership, version stability and actual-result checks for notebook 38."""

from __future__ import annotations

import asyncio
import json
import sys
from types import SimpleNamespace

import pytest

from fsi_workshop import toolbox_lab as lab


@pytest.fixture
def legacy_toolbox_sdk(monkeypatch):
    """An owned transport and caller-owned client with observable lifetimes."""
    events = []
    options = {}
    failure = {"stage": None}
    server = object()

    def enter_stage(stage):
        events.append(stage)
        if failure["stage"] == stage:
            raise RuntimeError(stage)

    class Credential:
        async def get_token(self, scope):
            assert scope == "https://ai.azure.com/.default"
            enter_stage("auth")

    credential = Credential()

    class Transport:
        def __init__(self, supplied_credential, **kwargs):
            assert supplied_credential is credential
            assert kwargs["load_tools"] is False
            enter_stage("transport_create")

        def get_mcp_client(self):
            return server

        async def close(self):
            events.append("transport_close")

    class Client:
        def __init__(self, **kwargs):
            assert kwargs["server"] is server
            options["mode"] = kwargs["mode"]
            assert kwargs["read_timeout_seconds"] > 0

        async def __aenter__(self):
            enter_stage("client_enter")
            return self

        async def __aexit__(self, *exc):
            events.append("client_exit")

    class Wrapper:
        def __init__(self, *, mcp_client, allowed_tools, load_prompts, name, tool_result_content):
            # Only a negotiated client may be wrapped. No second HTTP transport
            # or dynamic authentication configuration can be supplied here.
            assert isinstance(mcp_client, Client)
            assert events[-1] == "client_enter"
            options["allowed_tools"] = allowed_tools
            options["load_prompts"] = load_prompts
            options["tool_result_content"] = tool_result_content

        async def __aenter__(self):
            enter_stage("wrapper_enter")
            return self

        async def __aexit__(self, *exc):
            events.append("wrapper_exit")

    monkeypatch.setitem(sys.modules, "mcp", SimpleNamespace(Client=Client))
    monkeypatch.setitem(sys.modules, "agent_framework", SimpleNamespace(MCPStreamableHTTPTool=Wrapper))
    monkeypatch.setitem(sys.modules, "agent_framework_foundry_hosting", SimpleNamespace(FoundryToolbox=Transport))
    return SimpleNamespace(events=events, options=options, failure=failure, credential=credential)


def test_toolbox_uses_legacy_negotiation_and_limits_discovery(legacy_toolbox_sdk):
    sdk = legacy_toolbox_sdk

    async def exercise():
        async with lab.open_foundry_toolbox(sdk.credential, "https://example.invalid/mcp"):
            sdk.events.append("body")

    asyncio.run(exercise())
    assert sdk.options == {"mode": "legacy", "allowed_tools": ["tool_search", "call_tool"],
                           "load_prompts": False, "tool_result_content": "content_only"}
    assert sdk.events == ["auth", "transport_create", "client_enter", "wrapper_enter", "body",
                          "wrapper_exit", "client_exit", "transport_close"]


@pytest.mark.parametrize("stage", ["auth", "client_enter", "wrapper_enter"])
def test_toolbox_initialization_failure_closes_only_acquired_resources(legacy_toolbox_sdk, stage):
    sdk = legacy_toolbox_sdk
    sdk.failure["stage"] = stage

    async def exercise():
        async with lab.open_foundry_toolbox(sdk.credential, "https://example.invalid/mcp"):
            pytest.fail("A failed initialization must not expose remote tools")

    with pytest.raises(RuntimeError, match=stage):
        asyncio.run(exercise())
    expected = {
        "auth": ["auth"],
        "client_enter": ["auth", "transport_create", "client_enter", "transport_close"],
        "wrapper_enter": ["auth", "transport_create", "client_enter", "wrapper_enter",
                          "client_exit", "transport_close"],
    }
    assert sdk.events == expected[stage]


@pytest.mark.parametrize("error", [RuntimeError, asyncio.CancelledError])
def test_toolbox_body_failure_or_cancellation_closes_in_ownership_order(legacy_toolbox_sdk, error):
    sdk = legacy_toolbox_sdk

    async def exercise():
        async with lab.open_foundry_toolbox(sdk.credential, "https://example.invalid/mcp"):
            raise error("stop")

    with pytest.raises(error, match="stop"):
        asyncio.run(exercise())
    assert sdk.events[-3:] == ["wrapper_exit", "client_exit", "transport_close"]


def test_mcp_credential_refreshes_on_expiry_and_scope_change(monkeypatch):
    calls = []
    monkeypatch.setattr(lab.time, "time", lambda: 1000)

    class Credential:
        def get_token(self, *scopes, **kwargs):
            calls.append((scopes, kwargs))
            return SimpleNamespace(token="redacted-test-value", expires_on=1500)

    async def exercise():
        credential = lab.RefreshingMcpCredential(Credential())
        first = await credential.get_token("scope-a")
        assert await credential.get_token("scope-a") is first
        assert len(calls) == 1
        await credential.get_token("scope-b")
        assert len(calls) == 2
        monkeypatch.setattr(lab.time, "time", lambda: 1400)
        await credential.get_token("scope-b")
        assert len(calls) == 3
        await credential.get_token("scope-b", claims="new-challenge")
        assert calls[-1][1] == {"claims": "new-challenge"}

    asyncio.run(exercise())


class ToolboxStore:
    def __init__(self):
        self.versions = []
        self.default_version = None
        self.updates = []

    def get(self, name):
        from azure.core.exceptions import ResourceNotFoundError
        if not self.versions:
            raise ResourceNotFoundError("Missing toolbox")
        return SimpleNamespace(default_version=self.default_version)

    def list_versions(self, name):
        return list(self.versions)

    def create_version(self, name, **kwargs):
        version = SimpleNamespace(name=name, version=str(len(self.versions) + 1), **kwargs)
        self.versions.append(version)
        if self.default_version is None:
            self.default_version = version.version
        return version

    def get_version(self, name, version):
        return next(item for item in self.versions if item.version == version)

    def update(self, name, default_version):
        self.updates.append(default_version)
        self.default_version = default_version


def test_stage_does_not_promote_and_rerun_preserves_promoted_default():
    pytest.importorskip("azure.ai.projects", minversion="2.12.0")
    client = SimpleNamespace(toolboxes=ToolboxStore())
    staged = lab.stage_versions(client)
    assert staged == {"baseline_version": "1", "staged_version": "2",
                      "default_before": "1", "default_after": "1"}
    assert lab.promote_version(client, "2")["default_after"] == "2"
    repeated = lab.stage_versions(client)
    assert repeated["default_before"] == repeated["default_after"] == "2"
    assert len(client.toolboxes.versions) == 2


def test_foreign_toolbox_is_never_modified():
    pytest.importorskip("azure.ai.projects", minversion="2.12.0")
    store = ToolboxStore()
    store.create_version(lab.TOOLBOX_NAME, metadata={"purpose": "other"})
    client = SimpleNamespace(toolboxes=store)
    with pytest.raises(PermissionError):
        lab.stage_versions(client)
    with pytest.raises(PermissionError):
        lab.promote_version(client, "1")
    assert store.updates == []
    assert len(store.versions) == 1


@pytest.mark.parametrize("approved", [False, None, 1, "yes"])
def test_approval_denies_before_config_credentials_and_network(monkeypatch, approved):
    def forbidden():
        raise AssertionError("Unapproved code reached the data plane")
    monkeypatch.setattr(lab, "snapshot_cents", forbidden)
    with pytest.raises(PermissionError):
        asyncio.run(lab.run_toolbox_demo("1", approved=approved))
    assert lab.demonstrate_approval_denial()["network_calls"] == 0


def test_approved_fixed_calculation_executes_once_and_checks_real_result():
    class Remote:
        def __init__(self):
            self.requests = []

        async def call_tool(self, tool_name, **kwargs):
            self.requests.append((tool_name, kwargs))
            return "MERIDIAN_NET_MOVEMENT_CENTS=350"

    remote = Remote()
    denied = lab.ApprovedCalculation(remote, "meridian_arithmetic", [100, 250])
    with pytest.raises(PermissionError):
        asyncio.run(denied.calculate())
    assert not remote.requests
    approved = lab.ApprovedCalculation(remote, "meridian_arithmetic", [100, 250], approved=True)
    assert asyncio.run(approved.calculate()) == "MERIDIAN_NET_MOVEMENT_CENTS=350"
    with pytest.raises(PermissionError):
        asyncio.run(approved.calculate())
    assert len(remote.requests) == 1
    tool_name, arguments = remote.requests[0]
    assert tool_name == "call_tool"
    assert arguments == {"name": "meridian_arithmetic", "arguments": {
        "code": 'signed_cents = [100, 250]\nprint("MERIDIAN_NET_MOVEMENT_CENTS={:+d}".format(sum(signed_cents)))',
    }}


@pytest.mark.parametrize("line", [
    "MERIDIAN_NET_MOVEMENT_CENTS=-10968202",
    "MERIDIAN_NET_MOVEMENT_CENTS: −10,968,202 USD cents",
    "MERIDIAN_NET_MOVEMENT_USD = -$109,682.02",
    "MERIDIAN_NET_MOVEMENT_USD = USD -109682.02",
])
def test_checked_movement_preserves_sign_units_and_wrapped_stdout(line):
    class Remote:
        async def call_tool(self, tool_name, **kwargs):
            return [SimpleNamespace(text="content_type='execution_output' text=" + repr(line + "\n"))]

    calculation = lab.ApprovedCalculation(Remote(), "meridian_arithmetic", [-10_968_205, 3], approved=True)
    assert asyncio.run(calculation.calculate()) == "MERIDIAN_NET_MOVEMENT_CENTS=-10968202"
    assert lab._movement_cents("MERIDIAN_NET_MOVEMENT_CENTS=+10,968,202") == 10_968_202


@pytest.mark.parametrize("result", [
    "MERIDIAN_NET_MOVEMENT_CENTS=3500", "MERIDIAN_NET_MOVEMENT_CENTS=-350",
    "MERIDIAN_NET_MOVEMENT_CENTS=3,50", "MERIDIAN_NET_MOVEMENT_CENTS=350.01",
    "MERIDIAN_NET_MOVEMENT_USD=$350.00", "MERIDIAN_NET_MOVEMENT_CENTS=$350",
    "MERIDIAN_NET_MOVEMENT_CENTS=350\nMERIDIAN_NET_MOVEMENT_CENTS=-350",
    "Expected MERIDIAN_NET_MOVEMENT_CENTS=350", "content_type='logs' text='MERIDIAN_NET_MOVEMENT_CENTS=350'",
])
def test_wrong_or_ambiguous_movement_fails_closed(result):
    class Remote:
        async def call_tool(self, tool_name, **kwargs):
            return result

    calculation = lab.ApprovedCalculation(Remote(), "meridian_arithmetic", [400, -50], approved=True)
    with pytest.raises(RuntimeError, match="independently checked"):
        asyncio.run(calculation.calculate())


def test_foundry_interpreter_stdout_survives_sdk_content_selection():
    """Replay the two competing result fields from the 17 Dec direct MCP call."""
    pytest.importorskip("agent_framework")
    from agent_framework import MCPStreamableHTTPTool
    from mcp.types import CallToolResult

    raw = CallToolResult.model_validate({
        "content": [{"type": "text", "annotations": {"audience": ["assistant"]},
                     "text": "content_type='execution_output' text='MERIDIAN_NET_MOVEMENT_CENTS=+10968202\\n'"}],
        "structuredContent": {"container_id": "cntr_redacted"},
        "isError": False,
    })
    assert not raw.is_error
    cents = [275473, 7754426, -7390246, 318878, 10009671]

    class Replay:
        def __init__(self, mode):
            self.sdk = MCPStreamableHTTPTool(name="receipt", url="https://example.invalid/mcp",
                                             tool_result_content=mode)

        async def call_tool(self, tool_name, **kwargs):
            return self.sdk._parse_tool_result_from_mcp(raw)

    async def exercise():
        old = lab.ApprovedCalculation(Replay("structured_first"), "meridian_arithmetic", cents, approved=True)
        with pytest.raises(RuntimeError, match="container_id") as exc:
            await old.calculate()
        assert "cntr_redacted" not in str(exc.value)
        call = lab.ApprovedCalculation(Replay("content_only"), "meridian_arithmetic", cents, approved=True)
        assert await call.calculate() == "MERIDIAN_NET_MOVEMENT_CENTS=10968202"

    asyncio.run(exercise())


@pytest.mark.parametrize("result, expected", [
    ([SimpleNamespace(type="image", text="MERIDIAN_NET_MOVEMENT_CENTS=350")], "['image']"),
    ([SimpleNamespace(type="text")], "ValueError"),
    ([], "<empty or non-text>"),
    ("sensitive-output MERIDIAN_NET_MOVEMENT_CENTS=351", "MERIDIAN_NET_MOVEMENT_<redacted>"),
    (TimeoutError("sensitive-output"), "TimeoutError"),
])
def test_interpreter_failure_preserves_safe_context_for_the_host(result, expected):
    class Remote:
        async def call_tool(self, tool_name, **kwargs):
            if isinstance(result, Exception):
                raise result
            return result

    call = lab.ApprovedCalculation(Remote(), "meridian_arithmetic", [350], approved=True)
    with pytest.raises(RuntimeError) as exc:
        asyncio.run(call.calculate())
    assert call.error is exc.value and call.calls == 1
    message = str(call.error)
    assert "content_types=" in message and "elapsed=" in message and expected in message
    assert "sensitive-output" not in message and exc.value.__suppress_context__


def test_plausible_prose_is_not_an_interpreter_receipt():
    class Remote:
        async def call_tool(self, tool_name, **kwargs):
            return "I think the total is 350"
    calculation = lab.ApprovedCalculation(Remote(), "meridian_arithmetic", [350], approved=True)
    with pytest.raises(RuntimeError, match="independently checked"):
        asyncio.run(calculation.calculate())
    assert calculation.error is not None


def test_search_unknown_envelope_is_not_treated_as_zero_matches():
    assert lab._search_matches(json.dumps({"tools": []})) == []
    with pytest.raises(ValueError, match="Unrecognized"):
        lab._search_matches(json.dumps({"error": "tool search failed"}))


def test_verified_no_match_is_distinct_from_other_tool_errors():
    pytest.importorskip("agent_framework")
    from agent_framework.exceptions import ToolExecutionException

    class Remote:
        message = f"No tools matched query '{lab.NO_MATCH_QUERY}'. Try a broader query."

        async def call_tool(self, tool_name, **kwargs):
            raise ToolExecutionException(self.message)

    remote = Remote()
    result = asyncio.run(lab.probe_negative_search(remote))
    assert result["kind"] == "mcp_tool_error_no_match"
    assert result["match_count"] == 0
    remote.message = "401 Unauthorized"
    with pytest.raises(ToolExecutionException, match="Unauthorized"):
        asyncio.run(lab.probe_negative_search(remote))


def test_negative_search_does_not_swallow_transport_failures():
    pytest.importorskip("agent_framework")

    class Remote:
        async def call_tool(self, tool_name, **kwargs):
            raise ConnectionError("Connection refused")

    with pytest.raises(ConnectionError, match="refused"):
        asyncio.run(lab.probe_negative_search(Remote()))


def test_snapshot_contains_only_bounded_synthetic_amounts(monkeypatch):
    rows = [{"record_type": "transaction", "synthetic": True, "amount": "1.23",
             "account_id": lab.SNAPSHOT_ACCOUNT_ID, "status": "posted", "currency": "USD",
             "direction": "credit", "booked_at": "2026-10-01", "transaction_id": str(i)}
            for i in range(5)]
    monkeypatch.setattr(lab, "load_dataset", lambda _: rows)
    assert lab.snapshot_cents() == [123] * 5
    rows[0]["synthetic"] = False
    with pytest.raises(ValueError, match="synthetic"):
        lab.snapshot_cents()


def test_snapshot_filters_account_status_and_preserves_debit_sign(monkeypatch):
    base = {"record_type": "transaction", "synthetic": True, "amount": "1.23",
            "account_id": lab.SNAPSHOT_ACCOUNT_ID, "status": "posted", "currency": "USD",
            "direction": "credit", "booked_at": "2026-10-01"}
    rows = [dict(base, transaction_id=str(i), direction="debit" if i == 2 else "credit")
            for i in reversed(range(5))]
    rows += [dict(base, transaction_id="other", account_id="another-account", amount="999"),
             dict(base, transaction_id="declined", status="declined", amount="999")]
    monkeypatch.setattr(lab, "load_dataset", lambda _: rows)
    assert lab.snapshot_cents() == [123, 123, -123, 123, 123]


@pytest.mark.parametrize("field,value", [("currency", "EUR"), ("direction", "unknown"),
                                       ("amount", "1.234"), ("amount", "-1"),
                                       ("amount", "NaN"), ("amount", "1000000.01")])
def test_snapshot_rejects_ambiguous_or_unbounded_values(monkeypatch, field, value):
    row = {"record_type": "transaction", "synthetic": True, "amount": "1.23",
           "account_id": lab.SNAPSHOT_ACCOUNT_ID, "status": "posted", "currency": "USD",
           "direction": "credit", "booked_at": "2026-10-01", "transaction_id": "a"}
    rows = [dict(row) for _ in range(5)]
    rows[0][field] = value
    monkeypatch.setattr(lab, "load_dataset", lambda _: rows)
    with pytest.raises(ValueError):
        lab.snapshot_cents()


@pytest.mark.parametrize("version", ["", "../1", "0", "-1", "latest", "1?token=x"])
def test_version_urls_reject_unpinned_or_injected_paths(version):
    with pytest.raises(ValueError):
        lab.toolbox_url(version)

"""Provisioning orchestration tests with fake clients and no network calls."""

from contextlib import nullcontext
from dataclasses import replace
from enum import Enum
from types import SimpleNamespace

import pytest

pytest.importorskip("azure.ai.projects")

from scripts import deploy_hosted_agent as hosted  # noqa: E402
from scripts import provision_foundry_agents as provision  # noqa: E402


def test_skill_failure_stops_provisioning_and_closes_client(monkeypatch):
    events = []
    client = SimpleNamespace(close=lambda: events.append("close"))
    monkeypatch.setattr(provision, "project_client", lambda: client)
    monkeypatch.setattr("sys.argv", ["provision_foundry_agents.py", "--skip-smoke"])

    def failed_skill(_client):
        raise RuntimeError("skill create failed")

    monkeypatch.setattr(provision, "provision_skill", failed_skill)
    monkeypatch.setattr(provision, "provision_toolbox", lambda *a: events.append("toolbox"))
    monkeypatch.setattr(provision, "provision_agents", lambda *a: events.append("agents"))
    assert provision.main() == 2
    assert events == ["close"]


def test_skill_uses_current_name_without_beta_wait(monkeypatch):
    calls = []

    def create(name, **kwargs):
        calls.append((name, kwargs))
        return SimpleNamespace(name=name, version="2")

    monkeypatch.setattr(provision, "create_skill", create)
    client = object()
    assert provision.provision_skill(client) == "fsiws-fraud-triage-procedure"
    assert calls[0][1]["client"] is client
    assert "wait_seconds" not in calls[0][1]


@pytest.mark.parametrize("connection", ["", "authenticated-toolbox-connection"])
def test_prompt_definitions_never_capture_transient_credentials(monkeypatch, connection):
    monkeypatch.setenv("FSI_TOOLBOX_MCP_CONNECTION", connection)
    calls = []
    mcp_calls = []

    def create(suffix, **kwargs):
        calls.append((suffix, kwargs))
        return SimpleNamespace(name=suffix, version="1")

    def mcp(name, **kwargs):
        mcp_calls.append((name, kwargs))
        assert kwargs["project_connection_id"] == connection
        return {"type": "mcp", "project_connection_id": connection}

    monkeypatch.setattr(provision, "create_prompt_agent", create)
    monkeypatch.setattr(provision, "toolbox_mcp_tool", mcp)
    provision.provision_agents(object())
    fraud = next(kwargs for suffix, kwargs in calls if suffix == "fraud-triage")
    assert fraud["tools"] == (
        [{"type": "mcp", "project_connection_id": connection}] if connection else []
    )
    assert len(mcp_calls) == bool(connection)


@pytest.mark.parametrize("connection", ["", "authenticated-toolbox-connection"])
def test_smoke_uses_runtime_tools_only_without_connection_and_reports_failure(
    monkeypatch, connection
):
    monkeypatch.setenv("FSI_TOOLBOX_MCP_CONNECTION", connection)
    calls = []
    tool = {"type": "mcp", "authorization": "synthetic-test-token"}
    mcp_calls = []

    def mcp(name):
        mcp_calls.append(name)
        return tool

    def run(suffix, prompt, **kwargs):
        calls.append((suffix, kwargs))
        return SimpleNamespace(
            ok=suffix != "quant-code", error="", summary=lambda: "synthetic response"
        )

    monkeypatch.setattr(provision, "run_agent", run)
    monkeypatch.setattr(provision, "toolbox_mcp_tool", mcp)
    assert provision.smoke_test(object()) == 2
    assert [suffix for suffix, _ in calls] == ["analyst-tools", "quant-code", "fraud-triage"]
    assert [kwargs.get("tools") for _, kwargs in calls] == [
        None, None, [tool] if not connection else None
    ]
    assert mcp_calls == (["fsiws-claude-toolbox"] if not connection else [])


@pytest.mark.parametrize("smoke_rc", [0, 2])
def test_provision_main_preserves_smoke_exit_code(monkeypatch, smoke_rc):
    closed = []
    monkeypatch.setattr("sys.argv", ["provision_foundry_agents.py"])
    monkeypatch.setattr(
        provision, "project_client", lambda: SimpleNamespace(close=lambda: closed.append(True))
    )
    monkeypatch.setattr(provision, "provision_skill", lambda client: provision.SKILL_NAME)
    monkeypatch.setattr(provision, "provision_toolbox", lambda *args: None)
    monkeypatch.setattr(provision, "provision_agents", lambda client: None)
    monkeypatch.setattr(provision, "smoke_test", lambda client: smoke_rc)
    monkeypatch.setattr(provision, "show", lambda client: None)
    assert provision.main() == smoke_rc
    assert closed == [True]


def test_search_connection_accepts_sdk_enum_value(monkeypatch):
    class Kind(Enum):
        SEARCH = "AzureAISearch"

    monkeypatch.delenv("FSI_TOOLBOX_SEARCH_CONNECTION", raising=False)
    client = SimpleNamespace(
        connections=SimpleNamespace(
            list=lambda: [SimpleNamespace(type=Kind.SEARCH, name="search-connection")]
        )
    )
    assert provision.find_search_connection(client) == "search-connection"


@pytest.fixture
def deployment(monkeypatch, tmp_path):
    monkeypatch.setattr(hosted, "REPO", tmp_path)
    source = tmp_path / "agent"
    source.mkdir()
    (source / "main.py").write_text("print('synthetic')", encoding="utf-8")
    (source / "requirements.txt").write_text("", encoding="utf-8")
    target = hosted.Target("messages", "hosted-analyst", source, "test agent")
    events = []
    kwargs_seen = []

    def deploy(*args, **kwargs):
        events.append("deploy")
        kwargs_seen.append(kwargs)
        return SimpleNamespace(version="4")

    def wait(*args, **kwargs):
        events.append("ready")
        return SimpleNamespace(status="active")

    def activate(suffix, version, **kwargs):
        assert suffix == target.suffix
        assert version == "4"
        events.append("activate")

    def identity(*args, **kwargs):
        events.append("identity")
        return {"principal_id": "synthetic-principal"}

    def run(*args, **kwargs):
        events.append("invoke")
        return "\n".join(hosted.SKILL_MARKERS)

    monkeypatch.setattr(hosted, "deploy_hosted_agent", deploy)
    monkeypatch.setattr(hosted, "wait_for_hosted_agent", wait)
    monkeypatch.setattr(hosted, "activate_agent", activate)
    monkeypatch.setattr(hosted, "hosted_agent_identity", identity)
    monkeypatch.setattr(hosted, "run_hosted_agent", run)
    return target, events, kwargs_seen


def test_hosted_pins_ready_version_before_smoke_and_forwards_policies(deployment):
    target, events, calls = deployment
    rai = object()
    egress = object()
    assert hosted.deploy_one(
        target, wait=True, smoke=True, client=object(), rai_config=rai, egress_policy=egress
    ) == 0
    assert events == ["deploy", "ready", "activate", "identity", "invoke"]
    assert calls[0]["rai_config"] is rai
    assert calls[0]["egress_policy"] is egress
    assert calls[0]["runtime"] == "python_3_13"


def test_hosted_no_wait_does_not_pin_or_invoke(deployment):
    target, events, _ = deployment
    assert hosted.deploy_one(target, wait=False, smoke=True, client=object()) == 0
    assert events == ["deploy"]


def test_hosted_skip_smoke_still_pins_ready_version(deployment):
    target, events, _ = deployment
    assert hosted.deploy_one(target, wait=True, smoke=False, client=object()) == 0
    assert events == ["deploy", "ready", "activate", "identity"]


@pytest.mark.parametrize("failure_at", ["deploy_hosted_agent", "wait_for_hosted_agent", "activate_agent"])
def test_hosted_failure_never_invokes(monkeypatch, deployment, failure_at):
    target, events, _ = deployment

    def fail(*args, **kwargs):
        raise RuntimeError("synthetic failure")

    monkeypatch.setattr(hosted, failure_at, fail)
    assert hosted.deploy_one(target, wait=True, smoke=True, client=object()) == 2
    assert "invoke" not in events
    if failure_at != "activate_agent":
        assert "activate" not in events


def test_hosted_missing_requirements_stops_before_api(deployment, tmp_path):
    target, events, _ = deployment
    incomplete = tmp_path / "incomplete-source"
    incomplete.mkdir()
    (incomplete / "main.py").write_text("print('synthetic')", encoding="utf-8")
    target = replace(target, source=incomplete)
    assert hosted.deploy_one(target, wait=True, smoke=True, client=object()) == 1
    assert events == []


@pytest.mark.parametrize("rai,egress", [(False, False), (True, False), (False, True), (True, True)])
def test_hosted_cli_policy_options_and_preview(monkeypatch, tmp_path, rai, egress):
    args = ["deploy_hosted_agent.py", "--agent", "sdk", "--skip-smoke"]
    if rai:
        args += ["--rai-policy-name", "workshop-policy"]
    if egress:
        policy = tmp_path / "egress.json"
        policy.write_text('{"credential_rules": []}', encoding="utf-8")
        args += ["--egress-policy", str(policy)]
    monkeypatch.setattr("sys.argv", args)
    clients = []
    deployments = []

    def client(**kwargs):
        clients.append(kwargs)
        return nullcontext(object())

    def deploy(target, **kwargs):
        deployments.append((target, kwargs))
        return 0

    monkeypatch.setattr(hosted, "project_client", client)
    monkeypatch.setattr(hosted, "deploy_one", deploy)
    assert hosted.main() == 0
    assert clients == [{"allow_preview": rai or egress}]
    assert len(deployments) == 1
    target, kwargs = deployments[0]
    assert target.key == "sdk"
    assert kwargs["wait"] is True
    assert kwargs["smoke"] is False
    if rai:
        assert kwargs["rai_config"].rai_policy_name == "workshop-policy"
    else:
        assert kwargs["rai_config"] is None
    if egress:
        assert kwargs["egress_policy"].credential_rules == []
    else:
        assert kwargs["egress_policy"] is None


@pytest.mark.parametrize("payload", ["[]", "{", '{"credentialRules": []}', '{"credential_rules": {}}'])
def test_invalid_egress_fails_before_client_creation(monkeypatch, tmp_path, payload):
    policy = tmp_path / "egress.json"
    policy.write_text(payload, encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["deploy_hosted_agent.py", "--egress-policy", str(policy)])
    monkeypatch.setattr(hosted, "project_client", lambda **kwargs: pytest.fail("unexpected client"))
    with pytest.raises(SystemExit) as exc:
        hosted.main()
    assert exc.value.code == 2


def test_status_remains_read_only_with_policy_options(monkeypatch):
    monkeypatch.setattr(
        "sys.argv", ["deploy_hosted_agent.py", "--status", "--egress-policy", "unused.json"]
    )
    monkeypatch.setattr(hosted, "status", lambda: 1)
    monkeypatch.setattr(hosted, "project_client", lambda **kwargs: pytest.fail("unexpected client"))
    assert hosted.main() == 1

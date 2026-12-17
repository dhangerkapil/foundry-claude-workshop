"""Offline contracts for the Foundry 2.12 helper surface.

The service fakes retain versions, so a second provision exercises reuse rather
than merely checking that a mock received the implementation's arguments.
"""

from __future__ import annotations

import io
import os
import re
import zipfile
from types import SimpleNamespace
from typing import Any

import pytest
import yaml

from fsi_workshop import foundry_agents as agents

pytest.importorskip("azure.ai.projects", minversion="2.12.0")
from azure.core.exceptions import (  # noqa: E402
    HttpResponseError,
    ResourceExistsError,
    ResourceNotFoundError,
)


class VersionStore:
    def __init__(self) -> None:
        self.versions: list[Any] = []
        self.created: list[dict[str, Any]] = []
        self.updates: list[dict[str, Any]] = []
        self.default_version = ""
        self.failure: Exception | None = None

    def list_versions(self, *args: Any, **kwargs: Any) -> list[Any]:
        if self.failure:
            raise self.failure
        return list(reversed(self.versions))

    def get(self, *args: Any, **kwargs: Any) -> Any:
        if self.failure:
            raise self.failure
        if not self.versions:
            raise ResourceNotFoundError("Resource is absent")
        return SimpleNamespace(
            versions=SimpleNamespace(latest=self.versions[-1]),
            default_version=self.default_version,
            agent_endpoint=self.updates[-1].get("agent_endpoint") if self.updates else None,
        )

    def get_version(self, *args: Any, **kwargs: Any) -> Any:
        version = kwargs.get("agent_version") or kwargs.get("version") or args[-1]
        for item in self.versions:
            if item.version == str(version):
                return item
        raise ResourceNotFoundError("Version is absent")

    def create_version(self, *args: Any, **kwargs: Any) -> Any:
        if self.failure:
            raise self.failure
        name = kwargs.get("agent_name") or kwargs.get("name") or args[0]
        self.created.append(dict(kwargs))
        version = SimpleNamespace(
            name=name,
            version=str(len(self.versions) + 1),
            status="active",
            metadata=kwargs.get("metadata", {}),
            definition=kwargs.get("definition"),
            description=kwargs.get("description"),
            tools=kwargs.get("tools", []),
            skills=kwargs.get("skills", []),
        )
        self.versions.append(version)
        return version

    def create_version_from_code(self, *args: Any, **kwargs: Any) -> Any:
        stream = kwargs["code"]
        assert stream.name.endswith(".zip")
        kwargs["uploaded_bytes"] = stream.read()
        return self.create_version(*args, **kwargs)

    def update(self, *args: Any, **kwargs: Any) -> Any:
        self.updates.append(dict(kwargs))
        self.default_version = kwargs["default_version"]
        return self.get()

    def update_details(self, *args: Any, **kwargs: Any) -> Any:
        self.updates.append(dict(kwargs))
        return self.get()


class SkillStore:
    """The 2.12 responses have no state or instruction fields."""

    def __init__(self) -> None:
        self.versions: list[Any] = []
        self.inline: dict[str, Any] = {}
        self.created: list[dict[str, Any]] = []
        self.default_version = ""
        self.failure: Exception | None = None
        self.create_failure: Exception | None = None
        self.create_attempts = 0

    def get(self, name: str) -> Any:
        if self.failure:
            raise self.failure
        if not self.versions:
            raise ResourceNotFoundError("Skill is absent")
        return SimpleNamespace(
            name=name,
            default_version=self.default_version,
            latest_version=self.versions[-1].version,
        )

    def list(self) -> list[Any]:
        return self.versions

    def list_versions(self, name: str) -> list[Any]:
        return list(reversed(self.versions))

    def get_version(self, name: str, version: str) -> Any:
        for item in self.versions:
            if item.version == str(version):
                return item
        raise ResourceNotFoundError("Skill version is absent")

    def create(self, name: str, **kwargs: Any) -> Any:
        self.create_attempts += 1
        if self.create_failure:
            raise self.create_failure
        self.created.append(dict(kwargs))
        inline = kwargs["inline_content"]
        version = SimpleNamespace(
            name=name, version=str(len(self.versions) + 1), description=inline.description
        )
        self.versions.append(version)
        self.inline[version.version] = inline
        if kwargs.get("default"):
            self.default_version = version.version
        return version

    def download_version(self, name: str, version: str) -> list[bytes]:
        inline = self.inline[str(version)]
        header = yaml.safe_dump(
            {"name": name, "description": inline.description, "metadata": inline.metadata}
        )
        content = f"---\n{header}---\n\n{inline.instructions}\n"
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr(f"{name}/SKILL.md", content)
        return [buffer.getvalue()]


class ResponseClient:
    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.closed = False
        self.failure: Exception | None = None
        self.result = SimpleNamespace(
            status="completed",
            output_text="Synthetic triage complete.",
            output=[],
            usage=SimpleNamespace(input_tokens=11, output_tokens=7),
            error=None,
        )
        self.responses = SimpleNamespace(create=self.create)

    def create(self, **kwargs: Any) -> Any:
        self.requests.append(kwargs)
        if self.failure:
            raise self.failure
        return self.result

    def __enter__(self) -> ResponseClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.closed = True


class ProjectClient:
    def __init__(self) -> None:
        self.agents = VersionStore()
        self.toolboxes = VersionStore()
        self.skills = SkillStore()
        self.response_client = ResponseClient()
        self.openai_requests: list[dict[str, Any]] = []
        self.closed = False

    def get_openai_client(self, **kwargs: Any) -> ResponseClient:
        self.openai_requests.append(kwargs)
        return self.response_client

    def close(self) -> None:
        self.closed = True


@pytest.fixture(autouse=True)
def synthetic_config(monkeypatch: pytest.MonkeyPatch) -> None:
    models = SimpleNamespace(
        role=lambda role: SimpleNamespace(deployment=f"synthetic-{role}"),
        foundry=SimpleNamespace(base_url="https://example.invalid/anthropic"),
    )
    monkeypatch.setattr(agents, "get_config", lambda: (None, models))
    monkeypatch.setattr(agents, "project_endpoint", lambda: "https://example.invalid/api/projects/demo")


@pytest.fixture
def source(tmp_path):
    (tmp_path / "main.py").write_text("print('synthetic')\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("example-package==1.0\n", encoding="utf-8")
    return tmp_path


def test_project_client_defaults_to_ga_and_accepts_explicit_preview(monkeypatch) -> None:
    import azure.identity

    from fsi_workshop import auth

    credential = object()
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(azure.identity, "DefaultAzureCredential",
                        lambda **_: pytest.fail("project_client must use the tenant-pinned chain"))
    monkeypatch.setattr(auth, "get_credential", lambda: credential)
    monkeypatch.setattr(agents, "_require_sdk", lambda: lambda **kwargs: calls.append(kwargs))
    agents.project_client()
    agents.project_client(allow_preview=True)
    assert [call["allow_preview"] for call in calls] == [False, True]
    assert all(call["credential"] is credential for call in calls)


def test_new_agent_names_have_workshop_prefix_and_dns_shape() -> None:
    name = agents.agent_name("Credit_MEMO / One")
    assert name.startswith("fsiws-credit-memo")
    assert re.fullmatch(r"[a-z0-9][a-z0-9-]{0,61}[a-z0-9]", name)
    assert agents.agent_name("Credit_évidence").isascii()
    assert len(agents.agent_name("a" * 100)) <= 63
    assert not agents.agent_name("a" * 100 + "-").endswith("-")


def test_prompt_agent_reuses_content_and_routes_the_selected_version() -> None:
    client = ProjectClient()
    first = agents.create_prompt_agent("triage", instructions="Read only.", client=client)
    repeated = agents.create_prompt_agent("triage", instructions="Read only.", client=client)
    changed = agents.create_prompt_agent("triage", instructions="Read only. Cite evidence.", client=client)
    assert first.version == repeated.version
    assert changed.version != first.version
    assert len(client.agents.created) == 2
    assert first.definition.model == "synthetic-sonnet"
    assert first.metadata["purpose"] == "fsi-workshop"
    endpoint = client.agents.updates[-1]["agent_endpoint"]
    rules = endpoint.version_selector.version_selection_rules
    assert [(rule.agent_version, rule.traffic_percentage) for rule in rules] == [(changed.version, 100)]
    assert endpoint.protocol_configuration.responses is not None
    assert not client.closed


def test_create_does_not_turn_authorization_failure_into_a_new_resource() -> None:
    client = ProjectClient()
    client.agents.failure = HttpResponseError("Forbidden")
    with pytest.raises(HttpResponseError, match="Forbidden"):
        agents.create_prompt_agent("triage", instructions="Read only.", client=client)
    assert not client.agents.created


def test_prompt_agent_rejects_persisted_bearer_tokens_before_creating() -> None:
    client = ProjectClient()
    tool = {
        "type": "mcp",
        "server_label": "synthetic",
        "server_url": "https://example.invalid/mcp",
        "authorization": "synthetic-not-a-live-token",
    }
    with pytest.raises(ValueError, match="persist") as caught:
        agents.create_prompt_agent("triage", instructions="Read only.", tools=[tool], client=client)
    assert "connection" in str(caught.value).lower()
    assert "run_agent(tools=" not in str(caught.value)
    assert not client.agents.created
    assert not client.agents.updates


def test_run_binds_agent_endpoint_and_closes_only_its_response_client() -> None:
    client = ProjectClient()
    result = agents.run_agent(
        "triage", "Explain the alert.", conversation_id="conversation-example", client=client
    )
    assert result.ok
    assert (result.input_tokens, result.output_tokens) == (11, 7)
    assert client.openai_requests == [{"agent_name": "fsiws-triage"}]
    assert client.response_client.requests == [
        {"input": "Explain the alert.", "conversation": "conversation-example",
         "max_output_tokens": agents.AGENT_RUN_MAX_OUTPUT_TOKENS,
         "max_tool_calls": agents.AGENT_RUN_MAX_TOOL_CALLS}
    ]
    assert client.response_client.closed
    assert not client.closed


def test_run_caps_are_overridable() -> None:
    client = ProjectClient()
    agents.run_agent("triage", "Explain.", client=client, max_output_tokens=256, max_tool_calls=2)
    request = client.response_client.requests[0]
    assert (request["max_output_tokens"], request["max_tool_calls"]) == (256, 2)


@pytest.mark.parametrize("connection", [None, "", "   "])
def test_toolbox_mcp_requires_a_configured_connection_without_minting_tokens(monkeypatch, connection) -> None:
    from fsi_workshop import auth

    def no_token(*args: Any, **kwargs: Any) -> None:
        pytest.fail("Toolbox definitions must not acquire or persist a bearer token")

    monkeypatch.setattr(auth, "token_provider", no_token)
    with pytest.raises(ValueError, match="connection"):
        agents.toolbox_mcp_tool("fsiws-test-tools", project_connection_id=connection)


def test_toolbox_mcp_connection_mapping_is_stable_and_has_no_authorization(monkeypatch) -> None:
    from fsi_workshop import auth

    def no_token(*args: Any, **kwargs: Any) -> None:
        pytest.fail("A configured connection must not mint a bearer token")

    monkeypatch.setattr(auth, "token_provider", no_token)
    first = agents.toolbox_mcp_tool("fsiws-test-tools", project_connection_id="synthetic-connection")
    repeated = agents.toolbox_mcp_tool("fsiws-test-tools", project_connection_id="synthetic-connection")
    assert first == repeated
    assert first == {
        "type": "mcp",
        "server_label": "fsi_toolbox",
        "server_url": "https://example.invalid/api/projects/demo/toolboxes/fsiws-test-tools/mcp?api-version=v1",
        "require_approval": "never",
        "project_connection_id": "synthetic-connection",
    }


def test_owned_run_client_is_closed_on_transport_failure(monkeypatch) -> None:
    client = ProjectClient()
    client.response_client.failure = RuntimeError("Synthetic transport failure")
    monkeypatch.setattr(agents, "project_client", lambda **kwargs: client)
    result = agents.run_agent("triage", "Explain.")
    assert not result.ok
    assert "Synthetic transport failure" in result.error
    assert client.closed and client.response_client.closed


def test_structured_response_error_is_retained() -> None:
    client = ProjectClient()
    client.response_client.result.status = "failed"
    client.response_client.result.error = SimpleNamespace(code="tool_error", message="No matching tools")
    result = agents.run_agent("triage", "Explain.", client=client)
    assert not result.ok
    assert "tool_error" in result.error and "No matching tools" in result.error


@pytest.mark.parametrize(
    ("kind", "status", "error", "expected_error"),
    [
        pytest.param(
            "mcp_call", "failed",
            SimpleNamespace(code="tool_error", message="No matching tools"),
            "tool_error: No matching tools", id="failed-call-with-error",
        ),
        pytest.param(
            "mcp_list_tools", "",
            {"code": "permission_denied", "message": "Tool discovery was rejected"},
            "permission_denied: Tool discovery was rejected", id="discovery-error",
        ),
        pytest.param("mcp_call", "failed", None, "failed", id="failed-call-without-error"),
    ],
)
def test_completed_response_cannot_hide_a_tool_failure(kind, status, error, expected_error) -> None:
    client = ProjectClient()
    client.response_client.result.output = [
        SimpleNamespace(
            type=kind, name="synthetic_tool", status=status, error=error,
            arguments="{}", id="call-example",
        )
    ]
    result = agents.run_agent("triage", "Use the synthetic tool.", client=client)
    assert not result.ok
    assert "synthetic_tool" in result.error
    assert expected_error in result.error
    assert result.output_types == [kind]
    assert len(result.tool_calls) == 1
    call = result.tool_calls[0]
    assert call["status"] == status
    assert "error" in call
    if error is not None:
        assert expected_error in call["error"]
    assert call["call_id"] == "call-example"


def test_successful_tool_call_remains_a_successful_run() -> None:
    client = ProjectClient()
    client.response_client.result.output = [
        SimpleNamespace(type="mcp_call", name="synthetic_tool", status="completed", error=None)
    ]
    result = agents.run_agent("triage", "Use the synthetic tool.", client=client)
    assert result.ok
    assert not result.error
    assert result.tool_calls[0]["status"] == "completed"
    assert not result.tool_calls[0]["error"]


def test_toolbox_reuse_preserves_version_and_explicit_promotion() -> None:
    client = ProjectClient()
    tools = [{"type": "web_search", "name": "reference_search"}]
    first = agents.create_toolbox("fsiws-test-tools", tools=tools, client=client)
    repeated = agents.create_toolbox("fsiws-test-tools", tools=tools, client=client)
    staged = agents.create_toolbox(
        "fsiws-test-tools", tools=tools, description="New description", make_default=False, client=client
    )
    assert first.version == repeated.version
    assert staged.version != first.version
    assert len(client.toolboxes.created) == 2
    assert first.metadata["purpose"] == "fsi-workshop"
    assert client.toolboxes.default_version == first.version
    assert all(update["default_version"] == first.version for update in client.toolboxes.updates)


@pytest.mark.parametrize("description", ["Triage", "Triage --- with evidence"])
def test_skill_uses_ga_api_and_reuses_verified_inline_content(description) -> None:
    client = ProjectClient()  # Deliberately has no beta attribute.
    first = agents.create_skill(
        "fsiws-test-procedure", instructions="Check the evidence.", description=description, client=client
    )
    repeated = agents.create_skill(
        "fsiws-test-procedure", instructions="Check the evidence.", description=description, client=client
    )
    changed = agents.create_skill(
        "fsiws-test-procedure", instructions="Escalate missing evidence.", description=description, client=client
    )
    assert first.version == repeated.version
    assert changed.version != first.version
    assert len(client.skills.created) == 2
    assert client.skills.created[0]["inline_content"].metadata["purpose"] == "fsi-workshop"
    assert client.skills.default_version == changed.version


def test_skill_create_failure_is_not_reported_as_success() -> None:
    client = ProjectClient()
    client.skills.create_failure = HttpResponseError("Synthetic server_error")
    with pytest.raises(HttpResponseError, match="server_error"):
        agents.create_skill("fsiws-test-procedure", instructions="Check evidence.", client=client)


def test_skill_conflict_explains_stuck_resource_and_prerequisites_before_create(monkeypatch) -> None:
    client = ProjectClient()
    conflict = ResourceExistsError("Conflict: Skill remains in Creating state")
    conflict.status_code = 409
    client.skills.failure = conflict

    def no_wait(seconds: float) -> None:
        pytest.fail("A stuck Creating conflict must fail fast")

    monkeypatch.setattr(agents.time, "sleep", no_wait)
    with pytest.raises(agents.SkillProvisioningError) as caught:
        agents.create_skill("fsiws-stuck-procedure", instructions="Check evidence.", client=client)
    message = str(caught.value).lower()
    for term in ("fsiws-stuck-procedure", "creating", "conflict", "storage", "network", "project", "identity", "blob", "write", "inspect"):
        assert term in message
    assert caught.value.__cause__ is conflict
    assert client.skills.create_attempts == 0
    assert not client.skills.versions


def test_skill_create_forbidden_explains_prerequisites_and_preserves_cause(monkeypatch) -> None:
    client = ProjectClient()
    forbidden = HttpResponseError("Forbidden: synthetic storage authorization failure")
    forbidden.status_code = 403
    client.skills.create_failure = forbidden

    def no_wait(seconds: float) -> None:
        pytest.fail("A forbidden skill create must fail fast")

    monkeypatch.setattr(agents.time, "sleep", no_wait)
    with pytest.raises(agents.SkillProvisioningError) as caught:
        agents.create_skill("fsiws-test-procedure", instructions="Check evidence.", client=client)
    message = str(caught.value).lower()
    for term in ("fsiws-test-procedure", "403", "storage", "network", "project", "identity", "blob", "write"):
        assert term in message
    assert caught.value.__cause__ is forbidden
    assert client.skills.create_attempts == 1
    assert not client.skills.versions


def test_skill_readiness_checks_version_without_polling_removed_state() -> None:
    client = ProjectClient()
    agents.create_skill("fsiws-test-procedure", instructions="Check evidence.", client=client)
    assert agents.wait_for_skill("fsiws-test-procedure", client=client) == "ready"
    assert agents.list_skills(client=client) == ["fsiws-test-procedure"]


def test_skill_readiness_times_out_when_no_version_is_readable(monkeypatch) -> None:
    clock = [0.0]
    monkeypatch.setattr(agents.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(agents.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + seconds))
    with pytest.raises(TimeoutError):
        agents.wait_for_skill("fsiws-missing", wait_seconds=2, client=ProjectClient())


def test_hosted_payload_and_unchanged_source_are_repeatable(source) -> None:
    client = ProjectClient()
    first = agents.deploy_hosted_agent("hosted", source, client=client)
    os.utime(source / "main.py", (1_700_000_000, 1_700_000_000))
    repeated = agents.deploy_hosted_agent("hosted", source, client=client)
    (source / "main.py").write_text("print('changed synthetic')\n", encoding="utf-8")
    changed = agents.deploy_hosted_agent("hosted", source, client=client)
    assert first.version == repeated.version
    assert changed.version != first.version
    assert len(client.agents.created) == 2
    definition = first.definition
    assert definition.code_configuration.runtime == "python_3_13"
    assert definition.code_configuration.dependency_resolution == "remote_build"
    assert definition.code_configuration.entry_point == ["python", "main.py"]
    assert [(item.protocol, item.version) for item in definition.protocol_versions] == [("responses", "2.0.0")]
    assert definition.environment_variables["ANTHROPIC_MODEL"] == "synthetic-sonnet"
    assert first.metadata["purpose"] == "fsi-workshop"
    assert not client.agents.updates, "Building a hosted version must not immediately redirect traffic"
    with zipfile.ZipFile(io.BytesIO(client.agents.created[0]["uploaded_bytes"])) as archive:
        assert archive.namelist() == ["main.py", "requirements.txt"]


@pytest.mark.parametrize("policy", [None, "rai", "egress"])
def test_hosted_preview_is_requested_only_for_optional_policies(source, monkeypatch, policy) -> None:
    from azure.ai.projects.models import EgressPolicy, RaiConfig

    client = ProjectClient()
    client_options: list[dict[str, Any]] = []

    def make_client(**kwargs: Any) -> ProjectClient:
        client_options.append(kwargs)
        return client

    monkeypatch.setattr(agents, "project_client", make_client)
    optional = {}
    if policy == "rai":
        optional["rai_config"] = RaiConfig(rai_policy_name="synthetic-policy")
    elif policy == "egress":
        optional["egress_policy"] = EgressPolicy(credential_rules=[])
    version = agents.deploy_hosted_agent("hosted", source, **optional)
    assert client_options[0].get("allow_preview", False) is (policy is not None)
    for key, value in optional.items():
        assert getattr(version.definition, key) == value
    assert client.closed


def test_zip_excludes_local_secrets_and_caches(source) -> None:
    for relative in (".env", ".env.local", ".venv/private.py", "__pycache__/cached.pyc", "node_modules/local.js"):
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("do not upload", encoding="utf-8")
    with zipfile.ZipFile(io.BytesIO(agents.zip_source(source))) as archive:
        assert set(archive.namelist()) == {"main.py", "requirements.txt"}


def test_messages_runtime_receives_model_id_for_alias_deployment(source, monkeypatch) -> None:
    runtime = source / "fsi-claude-hosted"
    runtime.mkdir()
    (runtime / "main.py").write_text("print('synthetic')\n", encoding="utf-8")
    (runtime / "requirements.txt").write_text("", encoding="utf-8")
    models = SimpleNamespace(
        role=lambda _: SimpleNamespace(deployment="alias", model_id="claude-sonnet-5-5"),
        foundry=SimpleNamespace(base_url="https://example.invalid/anthropic"),
    )
    monkeypatch.setattr(agents, "get_config", lambda: (None, models))
    client = ProjectClient()
    first = agents.deploy_hosted_agent("messages", runtime, client=client)
    assert first.definition.environment_variables["ANTHROPIC_MODEL"] == "alias"
    assert first.definition.environment_variables["FSI_CLAUDE_MODEL_ID"] == "claude-sonnet-5-5"
    with zipfile.ZipFile(io.BytesIO(client.agents.created[0]["uploaded_bytes"])) as archive:
        assert "fsi_workshop/thinking.py" in archive.namelist()


@pytest.mark.parametrize(
    ("foundry", "expected"),
    [
        (SimpleNamespace(resource="kd-example", base_url=""),
         {"ANTHROPIC_FOUNDRY_RESOURCE": "kd-example"}),
        (SimpleNamespace(resource="", base_url="https://example.invalid/anthropic/"),
         {"ANTHROPIC_FOUNDRY_BASE_URL": "https://example.invalid/anthropic"}),
    ],
)
def test_hosted_definition_carries_exactly_one_nonempty_locator(source, monkeypatch, foundry, expected) -> None:
    models = SimpleNamespace(role=lambda role: SimpleNamespace(deployment=f"synthetic-{role}"), foundry=foundry)
    monkeypatch.setattr(agents, "get_config", lambda: (None, models))
    env = agents.deploy_hosted_agent("hosted", source, client=ProjectClient()).definition.environment_variables
    locators = {k: v for k, v in env.items() if k in (
        "ANTHROPIC_FOUNDRY_RESOURCE", "ANTHROPIC_FOUNDRY_BASE_URL", "ANTHROPIC_BASE_URL")}
    assert locators == expected


def test_hosted_deploy_refuses_config_without_a_locator(source, monkeypatch) -> None:
    models = SimpleNamespace(role=lambda role: SimpleNamespace(deployment="d"),
                             foundry=SimpleNamespace(resource="", base_url=""))
    monkeypatch.setattr(agents, "get_config", lambda: (None, models))
    client = ProjectClient()
    with pytest.raises(ValueError, match="foundry.resource or foundry.base_url"):
        agents.deploy_hosted_agent("hosted", source, client=client)
    assert not client.agents.created


def test_hosted_wait_surfaces_failed_build_without_invoking() -> None:
    client = ProjectClient()
    client.agents.versions.append(SimpleNamespace(version="1", status="failed"))
    with pytest.raises(RuntimeError, match="failed"):
        agents.wait_for_hosted_agent("hosted", "1", client=client)
    assert not client.response_client.requests
    assert not client.closed

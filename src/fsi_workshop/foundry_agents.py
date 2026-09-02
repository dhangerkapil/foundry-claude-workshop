"""Foundry Agent Service for Claude - create, run and inspect server-side agents.

Why this module exists
----------------------
Everything else in this workshop runs Claude either through the Messages API or
through the Claude Agent SDK, and in both cases the agent lives on the learner's
machine. Nothing appears in the Foundry portal. That is a real gap: a bank that
has standardised on Foundry expects its agents to be *registered artefacts* with
versions, an owner and an audit trail, not a Python file on someone's laptop.

This module closes that gap. Agents created here are visible in the Foundry
portal under Agents, they are versioned by the service, and they run Claude.

The API distinction this module exists to teach
-----------------------------------------------
Microsoft Foundry exposes TWO agent APIs on the same project endpoint, and they
behave differently for Claude:

    /assistants  - the older OpenAI-style assistants/threads/runs API.
                   Creating a Claude-backed assistant returns HTTP 200 and the
                   agent shows up. Every RUN then fails with
                       invalid_deployment: "Requested API is currently not supported"
                   Verified live, with a same-project gpt-4o control that
                   succeeded at the same moment. See probe_assistants_api().

    /agents      - the newer versioned Agents API, driven through
                   ``responses.create``. This one RUNS Claude, including
                   server-side tools. This is the API the workshop uses.

The failure mode is nasty precisely because *creation succeeds*. A team can
build, register and demo an agent and only discover at run time that the model
was never supported. Half a workshop's debugging time can disappear here.

REJECTED: using the /assistants API for parity with the older Foundry samples,
because it cannot execute Claude at all. Parity with a sample is worth nothing
if the code cannot run.

Deletion policy
---------------
This module deliberately provides NO agent-deletion function. See the block at
the bottom of this file. Workshop agents must persist so a learner can inspect
them in the portal after the lab ends.
"""

from __future__ import annotations

import io
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import get_config, load_env

# Every artefact this workshop creates in a shared Foundry project carries this
# prefix. The reference project already holds 40-plus agents from an unrelated
# workshop; without a prefix a learner cannot tell which ones are theirs, and an
# instructor cannot clean up afterwards without reading each one.
WORKSHOP_PREFIX = "fsi-"

# Foundry agent names are DNS-label shaped: alphanumeric at both ends, hyphens
# permitted in the middle, 63 characters maximum. An underscore returns
# `invalid_parameters` with a message that never names the offending field,
# which is a slow thing to debug from a notebook.
MAX_AGENT_NAME = 63


class FoundryAgentsUnavailable(RuntimeError):
    """Raised when azure-ai-projects or a project endpoint is not available."""


def _require_sdk() -> Any:
    try:
        from azure.ai.projects import AIProjectClient
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise FoundryAgentsUnavailable(
            "azure-ai-projects is not installed. Install it with:\n"
            "    pip install -e .[agents]"
        ) from exc
    return AIProjectClient


def project_endpoint() -> str:
    """Return the Foundry project endpoint, from .env or config/models.yaml.

    The project endpoint is a DIFFERENT URL from the Anthropic inference base
    URL used everywhere else in this workshop:

        inference : https://<resource>.services.ai.azure.com/anthropic
        project   : https://<resource>.services.ai.azure.com/api/projects/<project>

    Pointing the Agents SDK at the inference URL produces a 404 that reads like
    the feature is missing rather than like the URL is wrong.
    """
    load_env()
    env, models = get_config()
    endpoint = env.project_endpoint or models.foundry.project_endpoint
    if not endpoint:
        raise FoundryAgentsUnavailable(
            "No project endpoint. Set FOUNDRY_PROJECT_ENDPOINT in .env, or "
            "foundry.project_endpoint in config/models.yaml."
        )
    return endpoint.rstrip("/")


def project_client(*, allow_preview: bool = True) -> Any:
    """Return an AIProjectClient authenticated with Entra ID.

    Note the credential scope is handled by the SDK and targets the project
    audience (``https://ai.azure.com/.default``), not the inference audience
    (``https://cognitiveservices.azure.com/.default``). A token minted for one
    is rejected by the other with a 401 that does not explain why.

    ``allow_preview`` defaults to True because most of what this workshop touches
    - hosted agents, toolboxes, skills - is preview surface. The SDK only attaches
    the ``Foundry-Features`` header when this is set, and without that header the
    preview operations fail with errors that look like permissions problems rather
    than a missing opt-in.
    """
    from azure.identity import DefaultAzureCredential

    client_cls = _require_sdk()
    return client_cls(
        endpoint=project_endpoint(),
        credential=DefaultAzureCredential(),
        allow_preview=allow_preview,
    )


def agent_name(suffix: str) -> str:
    """Return a valid, prefixed Foundry agent name for ``suffix``."""
    raw = f"{WORKSHOP_PREFIX}{suffix}".lower().replace("_", "-")
    cleaned = "".join(ch if (ch.isalnum() or ch == "-") else "-" for ch in raw)
    cleaned = cleaned.strip("-")[:MAX_AGENT_NAME].rstrip("-")
    if not cleaned:
        raise ValueError(f"Cannot build a valid agent name from {suffix!r}")
    return cleaned


@dataclass
class AgentRun:
    """One agent invocation, flattened into the bits a lab actually prints."""

    status: str
    text: str
    output_types: list[str] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "completed" and not self.error

    def summary(self) -> str:
        head = f"status={self.status} outputs={self.output_types or ['-']}"
        if self.error:
            return f"{head}\nERROR: {self.error}"
        return f"{head}\ntokens in/out={self.input_tokens}/{self.output_tokens}"


def create_prompt_agent(
    suffix: str,
    *,
    instructions: str,
    model_role: str = "sonnet",
    tools: list[dict[str, Any]] | None = None,
    description: str = "",
    client: Any = None,
) -> Any:
    """Create (or add a version to) a Claude-backed Foundry prompt agent.

    Returns the SDK agent-version object. The agent is registered in the project
    and visible in the Foundry portal.

    ``model_role`` is a workshop role from config/models.yaml (``opus`` /
    ``sonnet`` / ``small``), not a raw deployment name, so a cohort running on a
    differently-named deployment does not have to edit every notebook.
    """
    from azure.ai.projects.models import PromptAgentDefinition

    deployment = get_config()[1].role(model_role).deployment
    owns_client = client is None
    client = client or project_client()
    try:
        return client.agents.create_version(
            agent_name=agent_name(suffix),
            definition=PromptAgentDefinition(
                model=deployment,
                instructions=instructions,
                tools=tools or [],
            ),
            description=description or None,
        )
    finally:
        if owns_client:
            client.close()


def run_agent(
    suffix: str,
    prompt: str,
    *,
    conversation_id: str | None = None,
    client: Any = None,
) -> AgentRun:
    """Run a registered Foundry agent and return a flattened result.

    Errors are captured rather than raised. A lab that demonstrates a failure
    mode needs the failure printed next to the success, not a traceback that
    stops the notebook.
    """
    owns_client = client is None
    client = client or project_client()
    name = agent_name(suffix)
    try:
        openai_client = client.get_openai_client()
        body: dict[str, Any] = {
            "input": prompt,
            "extra_body": {
                "agent_reference": {"name": name, "type": "agent_reference"}
            },
        }
        if conversation_id:
            body["conversation"] = conversation_id
        response = openai_client.responses.create(**body)
        return _flatten(response)
    except Exception as exc:  # noqa: BLE001 - surfaced, not swallowed
        return AgentRun(status="failed", text="", error=f"{type(exc).__name__}: {exc}")
    finally:
        if owns_client:
            client.close()


def _flatten(response: Any) -> AgentRun:
    output_types: list[str] = []
    tool_calls: list[dict[str, Any]] = []
    for item in getattr(response, "output", []) or []:
        kind = getattr(item, "type", "unknown")
        output_types.append(kind)
        if kind in {"function_call", "mcp_call", "custom_tool_call"}:
            tool_calls.append(
                {
                    "name": getattr(item, "name", ""),
                    "arguments": getattr(item, "arguments", ""),
                    "call_id": getattr(item, "call_id", None)
                    or getattr(item, "id", ""),
                }
            )
    usage = getattr(response, "usage", None)
    return AgentRun(
        status=getattr(response, "status", "unknown"),
        text=getattr(response, "output_text", "") or "",
        output_types=output_types,
        tool_calls=tool_calls,
        input_tokens=getattr(usage, "input_tokens", 0) or 0,
        output_tokens=getattr(usage, "output_tokens", 0) or 0,
    )


def list_workshop_agents(client: Any = None) -> list[dict[str, str]]:
    """Return the workshop-prefixed agents currently registered in the project."""
    owns_client = client is None
    client = client or project_client()
    try:
        found: list[dict[str, str]] = []
        for agent in client.agents.list():
            name = getattr(agent, "name", "")
            if not name.startswith(WORKSHOP_PREFIX):
                continue
            versions = getattr(agent, "versions", None)
            latest = getattr(versions, "latest", None) if versions else None
            definition = getattr(latest, "definition", None)
            found.append(
                {
                    "name": name,
                    "id": getattr(agent, "id", ""),
                    "kind": getattr(definition, "kind", "") if definition else "",
                    "model": getattr(definition, "model", "") if definition else "",
                }
            )
        return sorted(found, key=lambda item: item["name"])
    finally:
        if owns_client:
            client.close()


# ---------------------------------------------------------------------------
# The /assistants incompatibility
# ---------------------------------------------------------------------------


def probe_assistants_api(model_deployment: str) -> dict[str, Any]:
    """Create and run one agent on the LEGACY /assistants API. Returns evidence.

    This is the negative control for the whole Agent Service story. Run it with
    a Claude deployment and with a GPT deployment in the same session: creation
    succeeds for both, execution succeeds only for GPT.

    The created assistant is intentionally left in place, in line with the
    workshop's no-delete policy. It is prefixed so it is identifiable.
    """
    import time

    import requests

    from .auth import FOUNDRY_PROJECT_SCOPE, token_provider

    endpoint = project_endpoint()
    headers = {
        "Authorization": f"Bearer {token_provider(FOUNDRY_PROJECT_SCOPE)()}",
        "Content-Type": "application/json",
    }
    api = "?api-version=v1"
    evidence: dict[str, Any] = {"deployment": model_deployment}

    created = requests.post(
        f"{endpoint}/assistants{api}",
        headers=headers,
        json={
            "model": model_deployment,
            "name": agent_name(f"assistants-probe-{model_deployment}"),
            "instructions": "You are an FSI analyst. Answer in one sentence.",
        },
        timeout=60,
    )
    evidence["create_status"] = created.status_code
    if created.status_code >= 400:
        evidence["create_error"] = created.text[:400]
        return evidence
    assistant_id = created.json()["id"]
    evidence["assistant_id"] = assistant_id

    thread_id = requests.post(
        f"{endpoint}/threads{api}", headers=headers, json={}, timeout=60
    ).json()["id"]
    requests.post(
        f"{endpoint}/threads/{thread_id}/messages{api}",
        headers=headers,
        json={"role": "user", "content": "What is card-testing fraud?"},
        timeout=60,
    )
    run = requests.post(
        f"{endpoint}/threads/{thread_id}/runs{api}",
        headers=headers,
        json={"assistant_id": assistant_id},
        timeout=60,
    ).json()

    for _ in range(30):
        if run.get("status") in {"completed", "failed", "cancelled", "expired"}:
            break
        time.sleep(2)
        run = requests.get(
            f"{endpoint}/threads/{thread_id}/runs/{run['id']}{api}",
            headers=headers,
            timeout=60,
        ).json()

    evidence["run_status"] = run.get("status")
    last_error = run.get("last_error") or {}
    evidence["run_error_code"] = last_error.get("code", "")
    evidence["run_error_message"] = last_error.get("message", "")
    return evidence


# ---------------------------------------------------------------------------
# Toolbox and Skills
# ---------------------------------------------------------------------------


def create_toolbox(
    name: str,
    *,
    tools: list[Any],
    skills: list[Any] | None = None,
    description: str = "",
    make_default: bool = True,
    client: Any = None,
) -> Any:
    """Create a Foundry Toolbox version holding domain tools and optional skills.

    A Toolbox is Foundry-homed but not Foundry-bound: it is managed in the
    project and exposed over streamable-HTTP MCP at

        {project_endpoint}/toolboxes/{name}/mcp?api-version=v1

    so any MCP-capable client can consume it, including a Claude Agent SDK
    process running on a laptop. That is what makes it useful here - the tool
    governance stays in Foundry even when the agent loop does not.

    IMPORTANT: ``create_version`` does NOT promote the new version to default.
    Consumers resolve the toolbox by name and get ``default_version``, so a
    toolbox edited three times still serves version 1 and your fix appears to
    have done nothing. ``make_default`` promotes it, which is almost always what
    you meant. Set it False when you are deliberately staging a version for
    review before it goes live.
    """
    owns_client = client is None
    client = client or project_client()
    try:
        version = client.toolboxes.create_version(
            name,
            tools=tools,
            skills=skills or None,
            description=description or None,
        )
        if make_default:
            client.toolboxes.update(name, default_version=str(version.version))
        return version
    finally:
        if owns_client:
            client.close()


def toolbox_mcp_url(name: str) -> str:
    """Return the MCP consumer URL for a Toolbox.

    The ``?api-version=v1`` suffix is required. Without it the toolbox endpoint
    answers 400 while the agent is still enumerating tools, which surfaces as a
    generic "rejected the request" message rather than anything about versions.
    """
    return f"{project_endpoint()}/toolboxes/{name}/mcp?api-version=v1"


def toolbox_mcp_tool(
    name: str,
    *,
    server_label: str = "fsi_toolbox",
    require_approval: str = "never",
) -> dict[str, Any]:
    """Build the MCP tool definition that attaches a Toolbox to a Foundry agent.

    Authentication is the awkward part, and it is worth being explicit about it
    rather than letting a learner discover it through a 401.

    * A bare MCP tool with no credential gets ``401 PermissionDenied``. The
      toolbox endpoint requires client-side Entra authentication even though
      both the agent and the toolbox live in the same project.
    * Passing ``headers={"Authorization": ...}`` is REJECTED outright by the
      service: "Headers that can include sensitive information are not allowed
      in the headers property for MCP tools. Use project_connection_id instead."
    * The field that works is ``authorization``, carrying the RAW token with no
      ``Bearer `` prefix.

    Downside you must state to a customer, not hide: the token is captured into
    the stored agent version. Entra access tokens last about an hour, so an
    agent created this way stops being able to reach its own toolbox after that,
    and the failure appears as a tool error rather than an auth error. For
    anything beyond a lab, register the toolbox through a project connection and
    reference it with ``project_connection_id`` so the service holds the
    credential and refreshes it.

    REJECTED: shipping the ``authorization`` form as the recommended pattern,
    because a stored bearer token is both short-lived and a secret sitting in an
    agent definition that other project members can read.
    Second runtime constraint: an MCP tool definition accepts a ``description`` at CREATE time
    and then rejects it at RUN time with ``Unknown parameter:
    'tools[0].description'``. The agent therefore stores fine and fails only
    when someone invokes it. This helper does not emit ``description`` at all.
    """
    from .auth import FOUNDRY_PROJECT_SCOPE, token_provider

    return {
        "type": "mcp",
        "server_label": server_label,
        "server_url": toolbox_mcp_url(name),
        "require_approval": require_approval,
        "authorization": token_provider(FOUNDRY_PROJECT_SCOPE)(),
    }


def create_skill(
    name: str,
    *,
    instructions: str,
    description: str = "",
    wait_seconds: int = 120,
    client: Any = None,
) -> Any:
    """Create a versioned Foundry Skill from inline markdown content.

    Skills answer "HOW is this task performed"; tools answer "WHAT can be
    called". A skill is immutable once versioned, which is the property a bank's
    change-control process actually cares about: you can point at the exact
    procedure text that was in force on the day a decision was made.

    Skills live under the beta operation group in azure-ai-projects. A REST call
    to ``{project_endpoint}/skills`` returns 403, which reads like a permissions
    problem but is really the wrong route.
    Skills are provisioned ASYNCHRONOUSLY. ``create`` returns while the skill is
    still in state ``Creating``, and a second create against the same name in
    that window fails with ``conflict``. This helper waits for the skill to
    settle so a notebook cell can be re-run without a confusing error.
    """
    import time

    owns_client = client is None
    client = client or project_client()
    try:
        from azure.ai.projects.models import SkillInlineContent

        version = client.beta.skills.create(
            name,
            inline_content=SkillInlineContent(
                description=description or name,
                instructions=instructions,
            ),
            default=True,
        )
        for _ in range(int(wait_seconds / 3)):
            state = str(getattr(client.beta.skills.get(name), "state", "")).lower()
            if state and state not in {"creating", "updating", "pending"}:
                break
            time.sleep(3)
        return version
    finally:
        if owns_client:
            client.close()


def wait_for_skill(name: str, *, wait_seconds: int = 120, client: Any = None) -> str:
    """Block until ``name`` leaves a transitional state. Returns the final state."""
    import time

    owns_client = client is None
    client = client or project_client()
    try:
        state = ""
        for _ in range(int(wait_seconds / 3)):
            state = str(getattr(client.beta.skills.get(name), "state", "")).lower()
            if state and state not in {"creating", "updating", "pending"}:
                return state
            time.sleep(3)
        return state or "unknown"
    finally:
        if owns_client:
            client.close()


def list_skills(client: Any = None) -> list[str]:
    """Return the names of skills registered in the project."""
    owns_client = client is None
    client = client or project_client()
    try:
        return sorted(getattr(skill, "name", "") for skill in client.beta.skills.list())
    finally:
        if owns_client:
            client.close()


# ---------------------------------------------------------------------------
# Hosted agents
# ---------------------------------------------------------------------------


def zip_source(source_dir: Path) -> bytes:
    """Zip a hosted-agent source directory into an in-memory archive.

    Excludes the usual local noise. A hosted agent build that ships .venv or
    __pycache__ is both slow to upload and a way to leak a local .env into a
    shared registry.
    """
    skip_dirs = {".venv", "__pycache__", ".git", ".pytest_cache", "node_modules"}
    skip_files = {".env"}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(source_dir.rglob("*")):
            if not path.is_file():
                continue
            if set(path.relative_to(source_dir).parts) & skip_dirs:
                continue
            if path.name in skip_files:
                continue
            archive.write(path, path.relative_to(source_dir).as_posix())
    return buffer.getvalue()


class _NamedZipStream(io.BytesIO):
    """A BytesIO that carries a filename.

    ``create_version_from_code`` uploads the zip as a multipart part and takes the
    part filename from the stream's ``name``. A plain ``io.BytesIO`` has no name,
    so the service rejects the upload with

        bad_request: Code part filename must end with .zip.

    which reads like a problem with the archive rather than a missing attribute.
    ``io.BytesIO`` has no ``__dict__``, so the name cannot simply be assigned -
    hence the subclass.
    """

    name = "code.zip"


def deploy_hosted_agent(
    suffix: str,
    source_dir: Path,
    *,
    model_role: str = "sonnet",
    cpu: str = "1",
    memory: str = "2Gi",
    runtime: str = "python_3_13",
    entry_point: list[str] | None = None,
    environment_variables: dict[str, str] | None = None,
    description: str = "",
    client: Any = None,
) -> Any:
    """Deploy a container-hosted agent that brings its own Claude runtime.

    This is the architecturally important one. A hosted agent is
    bring-your-own-runtime: Foundry runs your container, and your code inside it
    calls Claude however it likes - here, the Anthropic Messages API directly,
    with the tool loop and the skill loading owned by your process.

    That is precisely why a hosted agent can use Claude features the prompt-agent
    runtime does not expose: it never goes through the prompt-agent runtime at
    all. The trade is that you now own the container, its dependencies and its
    patching, and you pay for the sandbox while it is warm rather than only while
    it is answering. Do not present hosted agents as strictly better; they are a
    different ownership boundary with a different bill.

    The zip must contain your entry point and a `requirements.txt` at the root.
    Foundry pip-installs it during provisioning (``remote_build``). There is no
    manifest file inside the zip - the manifest is this call's arguments.

    Verified against the SDK samples and the Learn how-to:
      - ``runtime``: "python_3_13" or "python_3_14" are the currently documented
        Python values. Older ones may still work but are not supported.
      - ``cpu`` / ``memory``: "0.5"/"1Gi", "1"/"2Gi", "2"/"4Gi". Memory uses the
        Kubernetes binary suffix ``Gi``. It is NOT the ``ContainerMemoryLimit``
        enum ("1g", "4g") - that belongs to the Code Interpreter tool and passing
        one of those values here fails.
      - ``protocol_versions``: Responses is at "2.0.0". The "1.0.0" strings in
        older samples are stale.

    This does NOT route traffic to the new version. See ``activate_hosted_agent``.
    """
    from azure.ai.projects.models import (
        CodeConfiguration,
        HostedAgentDefinition,
        ProtocolVersionRecord,
    )

    env: dict[str, str] = {
        "ANTHROPIC_MODEL": get_config()[1].role(model_role).deployment,
        "ANTHROPIC_BASE_URL": get_config()[1].foundry.base_url,
        "FOUNDRY_PROJECT_ENDPOINT": project_endpoint(),
        **(environment_variables or {}),
    }
    owns_client = client is None
    client = client or project_client()
    try:
        code = zip_source(source_dir)
        return client.agents.create_version_from_code(
            agent_name(suffix),
            definition=HostedAgentDefinition(
                cpu=cpu,
                memory=memory,
                code_configuration=CodeConfiguration(
                    runtime=runtime,
                    entry_point=entry_point or ["python", "main.py"],
                    dependency_resolution="remote_build",
                ),
                environment_variables=env,
                protocol_versions=[
                    ProtocolVersionRecord(protocol="responses", version="2.0.0")
                ],
            ),
            code=_NamedZipStream(code),
            description=description or None,
        )
    finally:
        if owns_client:
            client.close()


def wait_for_hosted_agent(
    suffix: str,
    version: str,
    *,
    timeout_s: int = 900,
    poll_s: int = 15,
    client: Any = None,
) -> Any:
    """Block until a hosted agent version leaves its provisioning state.

    Worth knowing before you watch this bar: ``remote_build`` means Foundry is
    pip-installing your requirements and building a container image. Several
    minutes is normal, and the first deploy of a given requirements set is the
    slowest. A ten-second timeout here will make a working deploy look broken.

    The state field is ``status`` on ``AgentVersionDetails``, and it reaches
    ``active``. It is NOT ``provisioning_state`` - that name appears on plenty of
    other Azure resources, and polling it here returns ``None`` forever, so a
    deploy that finished in four minutes looks like it hung until the timeout.

    ``status`` is also an enum, not a string. ``str(status)`` gives
    ``"AgentVersionStatus.ACTIVE"``, so a naive ``str(...).lower() == "active"``
    never matches and produces exactly the same false hang. Read ``.value``.

    Returns the final version object. Raises on a failed build so that a caller
    does not go on to invoke an agent that was never provisioned.
    """
    owns_client = client is None
    client = client or project_client()
    name = agent_name(suffix)
    deadline = time.monotonic() + timeout_s
    last = None
    try:
        while time.monotonic() < deadline:
            last = client.agents.get_version(agent_name=name, agent_version=version)
            raw = getattr(last, "status", "")
            state = str(getattr(raw, "value", raw) or "").lower()
            if state in ("active", "succeeded", "ready"):
                return last
            if state in ("failed", "canceled", "cancelled"):
                raise RuntimeError(f"hosted agent {name}:{version} build {state}")
            time.sleep(poll_s)
        raise TimeoutError(
            f"hosted agent {name}:{version} still provisioning after {timeout_s}s "
            f"(last status {getattr(last, 'status', 'unknown')})"
        )
    finally:
        if owns_client:
            client.close()


def hosted_agent_identity(suffix: str, version: str, client: Any = None) -> dict[str, str]:
    """Return the managed identity Foundry created for a hosted agent version.

    Foundry mints a dedicated Entra identity per hosted agent and injects it into
    the container, which is what lets the code inside call Azure services with no
    key and no pasted token.

    It does NOT automatically get data-plane access to your model endpoint. The
    identity exists, ``DefaultAzureCredential`` inside the container finds it, and
    the first Anthropic call still returns 401 until someone assigns a role. The
    principal id returned here is what you assign it to.
    """
    owns_client = client is None
    client = client or project_client()
    try:
        details = client.agents.get_version(
            agent_name=agent_name(suffix), agent_version=version
        )
        identity = getattr(details, "instance_identity", None)
        if identity is None:
            return {}
        return {
            "principal_id": getattr(identity, "principal_id", "") or "",
            "client_id": getattr(identity, "client_id", "") or "",
        }
    finally:
        if owns_client:
            client.close()


def activate_hosted_agent(suffix: str, version: str, client: Any = None) -> Any:
    """Pin 100% of traffic to one specific hosted agent version.

    Not required for a first deploy. Foundry sets a default rule of ``@latest`` at
    100%, so a newly deployed agent does serve traffic. Measured, not assumed -
    ``version_selection_rules`` reads ``agent_version='@latest'`` immediately
    after ``create_version_from_code``.

    Call this when you want to *pin* rather than follow latest: the useful case is
    holding production on version 3 while version 4 builds, or splitting traffic
    for a canary by passing two rules instead of one.

    The trade-off is real in both directions. ``@latest`` means a deploy goes live
    the moment it builds, with no gate. A pinned rule means a deploy that builds
    successfully serves nobody until someone remembers to move the pin.
    """
    from azure.ai.projects.models import (
        AgentEndpointConfig,
        FixedRatioVersionSelectionRule,
        ProtocolConfiguration,
        ResponsesProtocolConfiguration,
        VersionSelector,
    )

    owns_client = client is None
    client = client or project_client()
    try:
        return client.agents.update_details(
            agent_name=agent_name(suffix),
            agent_endpoint=AgentEndpointConfig(
                version_selector=VersionSelector(
                    version_selection_rules=[
                        FixedRatioVersionSelectionRule(
                            agent_version=version, traffic_percentage=100
                        )
                    ]
                ),
                protocol_configuration=ProtocolConfiguration(
                    responses=ResponsesProtocolConfiguration()
                ),
            ),
        )
    finally:
        if owns_client:
            client.close()


def run_hosted_agent(suffix: str, prompt: str, *, client: Any = None) -> str:
    """Invoke a hosted agent.

    Note the difference from ``run_agent``: a hosted agent gets its own bound
    client via ``get_openai_client(agent_name=...)``, which targets
    ``/agents/{name}/endpoint/protocols/openai/responses``. It does NOT use the
    ``agent_reference`` extra_body that prompt agents use - that is the shared
    project route and it will not find a hosted agent.
    """
    owns_client = client is None
    client = client or project_client()
    try:
        with client.get_openai_client(agent_name=agent_name(suffix)) as oai:
            return oai.responses.create(input=prompt).output_text
    finally:
        if owns_client:
            client.close()


# ---------------------------------------------------------------------------
# DELETION IS DELIBERATELY NOT IMPLEMENTED
# ---------------------------------------------------------------------------
#
# The workshop owner requires that agents created during a lab REMAIN in the
# Foundry project after the lab finishes. Two reasons:
#
#   1. Half the teaching value is a learner opening the Foundry portal and
#      seeing their own agent listed with its versions and its model. An agent
#      that deletes itself in the last cell teaches nothing.
#   2. In a shared project a delete is not reversible and not obviously scoped.
#      A cleanup helper that takes a name prefix is one typo away from removing
#      another team's agents.
#
# The SDK does expose deletion, and the code below is what it would look like.
# It is commented out on purpose. Do not uncomment it in learner-facing code.
#
# def delete_agent(suffix: str, client: Any = None) -> None:
#     """DISABLED. Workshop agents must persist - see the note above."""
#     client = client or project_client()
#     client.agents.delete(agent_name(suffix))
#
# def delete_toolbox(name: str, client: Any = None) -> None:
#     """DISABLED. Workshop toolboxes must persist - see the note above."""
#     client = client or project_client()
#     client.toolboxes.delete(name)
#
# Instructor cleanup, when a cohort really is finished, is a deliberate manual
# step documented in docs/delivery/cleanup.md. It is not a function a notebook
# can call by accident.

__all__ = [
    "AgentRun",
    "FoundryAgentsUnavailable",
    "WORKSHOP_PREFIX",
    "agent_name",
    "create_prompt_agent",
    "create_skill",
    "create_toolbox",
    "deploy_hosted_agent",
    "list_skills",
    "list_workshop_agents",
    "probe_assistants_api",
    "project_client",
    "project_endpoint",
    "run_agent",
    "toolbox_mcp_tool",
    "toolbox_mcp_url",
    "zip_source",
]

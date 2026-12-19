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
                   Historical control evidence is retained in the dated
                   compatibility record. See probe_assistants_api(); current
                   workshop control deployments must satisfy the 5.5 policy.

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

import hashlib
import io
import json
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from .config import get_config, load_env

# Every artefact this workshop creates in a shared Foundry project carries this
# prefix. The reference project already holds 40-plus agents from an unrelated
# workshop; without a prefix a learner cannot tell which ones are theirs, and an
# instructor cannot clean up afterwards without reading each one.
WORKSHOP_PREFIX = "fsiws-"

# Foundry agent names are DNS-label shaped: alphanumeric at both ends, hyphens
# permitted in the middle, 63 characters maximum. An underscore returns
# `invalid_parameters` with a message that never names the offending field,
# which is a slow thing to debug from a notebook.
MAX_AGENT_NAME = 63


class FoundryAgentsUnavailable(RuntimeError):
    """Raised when azure-ai-projects or a project endpoint is not available."""


class SkillProvisioningError(RuntimeError):
    """A skill upload prerequisite failed or a prior creation is still stuck."""


def _require_sdk() -> Any:
    try:
        from azure.ai.projects import AIProjectClient
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise FoundryAgentsUnavailable(
            "azure-ai-projects is not installed. Install it with:\n"
            "    uv sync --locked --extra foundry"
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


def project_client(*, allow_preview: bool = False) -> Any:
    """Return an AIProjectClient authenticated with Entra ID.

    The SDK uses ``https://ai.azure.com/.default``. In SDK 2.12, skills,
    toolboxes, hosted code deployment and agent-bound Responses clients are GA.
    Opt in only for preview configuration such as RAI attachment or hosted
    egress credential rules. Supplied clients must have the same opt-in when
    callers attach these preview fields.

    The credential is the workshop chain (``auth.get_credential``), which pins
    ``AZURE_TENANT_ID``. A bare ``DefaultAzureCredential`` asks the Azure CLI for
    a token in the CLI's *default* tenant, so a learner whose default is another
    tenant is refused with a permissions error for an identity they do not
    recognise.
    """
    from fsi_workshop.auth import get_credential

    client_cls = _require_sdk()
    return client_cls(
        endpoint=project_endpoint(),
        credential=get_credential(),
        allow_preview=allow_preview,
    )


def agent_name(suffix: str) -> str:
    """Return a valid, prefixed Foundry agent name for ``suffix``."""
    raw = f"{WORKSHOP_PREFIX}{suffix}".lower().replace("_", "-")
    cleaned = "".join(ch if (ch.isascii() and ch.isalnum() or ch == "-") else "-" for ch in raw)
    cleaned = cleaned.strip("-")[:MAX_AGENT_NAME].rstrip("-")
    if not cleaned:
        raise ValueError(f"Cannot build a valid agent name from {suffix!r}")
    return cleaned


def _fingerprint(value: Any) -> str:
    """Hash desired content, including SDK models, without persisting secrets."""
    encoded = json.dumps(
        value, sort_keys=True, separators=(",", ":"),
        default=lambda model: model.as_dict(),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _metadata(fingerprint: str) -> dict[str, str]:
    return {"purpose": "fsi-workshop", "fsiws_content_sha256": fingerprint}


def _matching_version(operation: Any, fingerprint: str, **kwargs: Any) -> Any:
    """Reuse a healthy matching version; only a missing resource means create."""
    from azure.core.exceptions import ResourceNotFoundError

    try:
        for version in operation(**kwargs):
            metadata = getattr(version, "metadata", None) or {}
            raw = getattr(version, "status", "")
            state = str(getattr(raw, "value", raw) or "").lower()
            if (metadata.get("fsiws_content_sha256") == fingerprint
                    and metadata.get("purpose") == "fsi-workshop"
                    and state not in {"failed", "canceled", "cancelled", "deleting", "deleted"}):
                return version
    except ResourceNotFoundError:
        pass
    return None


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
    rai_config: Any = None,
    client: Any = None,
) -> Any:
    """Create or reuse a Claude prompt agent version and pin its endpoint.

    Returns the SDK agent-version object. The agent is registered in the project
    and visible in the Foundry portal.

    ``model_role`` is a workshop role from config/models.yaml (``opus`` /
    ``sonnet`` / ``small``), not a raw deployment name, so a cohort running on a
    differently-named deployment does not have to edit every notebook.
    """
    from azure.ai.projects.models import PromptAgentDefinition, Tool

    if any(tool.get("authorization") for tool in tools or []):
        raise ValueError(
            "Do not persist MCP bearer tokens. Configure an Entra-authenticated "
            "project connection and use project_connection_id."
        )
    deployment = get_config()[1].role(model_role).deployment
    definition = PromptAgentDefinition(
        # Azure model deserialization accepts REST tool mappings at runtime.
        model=deployment, instructions=instructions, tools=cast(list[Tool], tools or []),
        **({"rai_config": rai_config} if rai_config is not None else {}),
    )
    fingerprint = _fingerprint({"definition": definition, "description": description})
    owns_client = client is None
    client = client or project_client(allow_preview=rai_config is not None)
    try:
        version = _matching_version(
            client.agents.list_versions, fingerprint, agent_name=agent_name(suffix),
        )
        if version is None:
            version = client.agents.create_version(
                agent_name=agent_name(suffix), definition=definition,
                metadata=_metadata(fingerprint), description=description or None,
            )
        activate_agent(suffix, str(version.version), client=client)
        return version
    finally:
        if owns_client:
            client.close()


# Per-run bounds for agent-bound Responses calls. The agent definition has no
# output cap, so each run carries one; the agent endpoint accepts and echoes both.
AGENT_RUN_MAX_OUTPUT_TOKENS = 2048
AGENT_RUN_MAX_TOOL_CALLS = 8


def run_agent(
    suffix: str,
    prompt: str,
    *,
    conversation_id: str | None = None,
    client: Any = None,
    max_output_tokens: int = AGENT_RUN_MAX_OUTPUT_TOKENS,
    max_tool_calls: int = AGENT_RUN_MAX_TOOL_CALLS,
) -> AgentRun:
    """Run a registered Foundry agent and return a flattened result.

    Errors are captured rather than raised. A lab that demonstrates a failure
    mode needs the failure printed next to the success, not a traceback that
    stops the notebook.

    Every run is bounded: ``max_output_tokens`` caps the answer and
    ``max_tool_calls`` caps the built-in tool calls the agent may make.
    """
    owns_client = client is None
    client = client or project_client()
    name = agent_name(suffix)
    try:
        body: dict[str, Any] = {
            "input": prompt,
            "max_output_tokens": max_output_tokens,
            "max_tool_calls": max_tool_calls,
        }
        if conversation_id:
            body["conversation"] = conversation_id
        with client.get_openai_client(agent_name=name) as openai_client:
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
    tool_errors: list[str] = []
    for item in getattr(response, "output", []) or []:
        kind = getattr(item, "type", "unknown")
        output_types.append(kind)
        if kind in {"function_call", "mcp_call", "custom_tool_call", "mcp_list_tools"}:
            status = getattr(item, "status", "") or ""
            error = getattr(item, "error", None)
            detail = _error_text(error)
            if error or status == "failed":
                tool_errors.append(f"{getattr(item, 'name', None) or kind}: {detail or status}")
            tool_calls.append(
                {
                    "name": getattr(item, "name", ""),
                    "arguments": getattr(item, "arguments", ""),
                    "call_id": getattr(item, "call_id", None)
                    or getattr(item, "id", ""),
                    "status": status,
                    "error": detail,
                }
            )
    usage = getattr(response, "usage", None)
    error = getattr(response, "error", None)
    errors = [_error_text(error), *tool_errors]
    return AgentRun(
        status=getattr(response, "status", "unknown"),
        text=getattr(response, "output_text", "") or "",
        output_types=output_types,
        tool_calls=tool_calls,
        input_tokens=getattr(usage, "input_tokens", 0) or 0,
        output_tokens=getattr(usage, "output_tokens", 0) or 0,
        error="; ".join(error for error in errors if error),
    )


def _error_text(error: Any) -> str:
    if not error:
        return ""
    if isinstance(error, dict):
        code, message = error.get("code", ""), error.get("message", str(error))
    else:
        code, message = getattr(error, "code", ""), getattr(error, "message", str(error))
    return f"{code}: {message}" if code else str(message)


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
        fingerprint = _fingerprint(
            {"tools": tools, "skills": skills or [], "description": description}
        )
        version = _matching_version(
            client.toolboxes.list_versions, fingerprint, name=name,
        )
        if version is None:
            version = client.toolboxes.create_version(
                name, tools=tools, skills=skills or None,
                metadata=_metadata(fingerprint), description=description or None,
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
    project_connection_id: str | None = None,
) -> dict[str, Any]:
    """Attach a Toolbox through an existing Entra-authenticated connection.

    The agent-bound endpoint rejects invocation-time ``tools`` overrides with
    HTTP 400. Persist a stable connection reference in the agent definition;
    do not store an expiring bearer token or inject one through ``run_agent``.
    Connection creation and its identity permissions are project prerequisites.
    The helper deliberately omits the MCP ``description`` field: older runtimes
    accepted it during creation but rejected it during invocation.
    """
    if not project_connection_id or not project_connection_id.strip():
        raise ValueError(
            "A configured Entra-authenticated project_connection_id is required "
            "for a Toolbox-bound agent; the agent endpoint rejects tools overrides."
        )
    return {
        "type": "mcp",
        "server_label": server_label,
        "server_url": toolbox_mcp_url(name),
        "require_approval": require_approval,
        "project_connection_id": project_connection_id.strip(),
    }


def create_skill(
    name: str,
    *,
    instructions: str,
    description: str = "",
    wait_seconds: int = 120,
    client: Any = None,
) -> Any:
    """Create or reuse a GA skill and verify the resulting version is readable.

    SDK 2.12 returns a SkillVersion synchronously; it has no ``state`` field.
    ``wait_seconds`` bounds retries for a briefly unavailable read after create,
    not polling of a removed preview state. For reuse, download the default
    version's SKILL.md and compare its actual instructions and description.
    """
    import yaml
    from azure.ai.projects.models import SkillInlineContent
    from azure.core.exceptions import HttpResponseError, ResourceExistsError, ResourceNotFoundError

    owns_client = client is None
    client = client or project_client()
    try:
        try:
            details = client.skills.get(name)
        except ResourceNotFoundError:
            details = None
        except ResourceExistsError as exc:
            raise SkillProvisioningError(
                f"Skill {name!r} is in a Creating/conflict state and cannot be reused. "
                "A failed package upload can leave a registered skill with no versions. "
                "Verify storage network access from the Foundry project and its managed "
                "identity's Storage Blob Data Contributor write permission, then inspect the "
                "stuck skill before retrying. This helper does not delete it."
            ) from exc
        default = getattr(details, "default_version", None)
        if default:
            current = client.skills.get_version(name, str(default))
            archive_bytes = b"".join(client.skills.download_version(name, str(default)))
            with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
                candidates = [p for p in archive.namelist() if p == "SKILL.md" or
                              p == f"{name}/SKILL.md"]
                if len(candidates) == 1:
                    markdown = archive.read(candidates[0]).decode("utf-8-sig")
                    lines = markdown.splitlines(keepends=True)
                    end = next((i for i in range(1, len(lines))
                                if lines[i].strip() == "---"), None)
                    if lines and lines[0].strip() == "---" and end is not None:
                        header = yaml.safe_load("".join(lines[1:end])) or {}
                        if (isinstance(header, dict)
                                and header.get("description") == (description or name)
                                and "".join(lines[end + 1:]).strip() == instructions.strip()):
                            return current

        try:
            version = client.skills.create(
                name,
                inline_content=SkillInlineContent(
                    description=description or name,
                    instructions=instructions,
                    metadata={"purpose": "fsi-workshop"},
                ),
                default=True,
            )
        except HttpResponseError as exc:
            if exc.status_code != 403:
                raise
            raise SkillProvisioningError(
                f"Skill {name!r} upload was forbidden (403). Verify storage network "
                "access from the Foundry project and its managed identity's Storage "
                "Blob Data Contributor write permission. The failed create may leave a "
                "Creating skill with no readable version; inspect it before retrying. "
                f"Service detail: {exc}"
            ) from exc
        if not getattr(version, "version", None):
            raise RuntimeError(f"skill {name} create returned no version")
        wait_for_skill(name, wait_seconds=wait_seconds, version=str(version.version), client=client)
        return version
    finally:
        if owns_client:
            client.close()


def wait_for_skill(
    name: str, *, wait_seconds: int = 120, version: str | None = None, client: Any = None,
) -> str:
    """Compatibility helper: return ``ready`` only when a GA version is readable.

    Only 404s are retried. Auth, throttling and service failures propagate so a
    failed create never becomes a false success after an arbitrary sleep.
    """
    from azure.core.exceptions import ResourceNotFoundError

    owns_client = client is None
    client = client or project_client()
    deadline = time.monotonic() + max(wait_seconds, 0)
    try:
        while True:
            try:
                selected = version or client.skills.get(name).default_version
                if not selected:
                    raise RuntimeError(f"skill {name} has no default version")
                found = client.skills.get_version(name, str(selected))
                if str(getattr(found, "version", "")) != str(selected):
                    raise RuntimeError(f"skill {name} did not return version {selected}")
                return "ready"
            except ResourceNotFoundError:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(f"skill {name} version not readable after {wait_seconds}s") from None
                time.sleep(min(3, remaining))
    finally:
        if owns_client:
            client.close()


def list_skills(client: Any = None) -> list[str]:
    """Return the names of skills registered in the project."""
    owns_client = client is None
    client = client or project_client()
    try:
        return sorted(getattr(skill, "name", "") for skill in client.skills.list())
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
    source_dir = Path(source_dir)
    if not source_dir.is_dir():
        raise ValueError(f"Hosted source directory does not exist: {source_dir}")
    skip_dirs = {".venv", "__pycache__", ".git", ".pytest_cache", ".ruff_cache", "node_modules"}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        def add_file(name: str, path: Path) -> None:
            # Stable metadata keeps version fingerprints independent of checkout time.
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())

        for path in sorted(source_dir.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            if set(path.relative_to(source_dir).parts) & skip_dirs:
                continue
            if path.name == ".env" or path.name.startswith(".env."):
                continue
            add_file(path.relative_to(source_dir).as_posix(), path)
        if source_dir.name == "fsi-claude-hosted":
            # Lab 36 uploads this archive directly, without hosted_lab.stage_runtime.
            for name in ("__init__.py", "thinking.py"):
                add_file(f"fsi_workshop/{name}", Path(__file__).with_name(name))
    return buffer.getvalue()


class _NamedZipStream(io.BytesIO):
    """A BytesIO that carries a filename.

    ``create_version_from_code`` uploads the zip as a multipart part and takes the
    part filename from the stream's ``name``. A plain ``io.BytesIO`` has no name,
    so the service rejects the upload with

        bad_request: Code part filename must end with .zip.

    which reads like a problem with the archive rather than a missing attribute.
    The subclass supplies the multipart filename consistently to every upload.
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
    rai_config: Any = None,
    egress_policy: Any = None,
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

    An unchanged definition and source archive reuses its existing version.
    Optional ``rai_config`` references an existing policy; it does not prove
    Claude filtering. Egress credential rules are preview; empty rules do not
    deny all network traffic. Neither feature is an application approval gate.

    This does NOT pin traffic to the version. Wait for the build, then call
    ``activate_agent``. A service default of @latest can still expose a newly
    built version; use a pinned existing endpoint for staged updates.
    """
    from azure.ai.projects.models import (
        CodeConfiguration,
        HostedAgentDefinition,
        ProtocolVersionRecord,
    )

    cfg = get_config()[1]
    model = cfg.role(model_role)
    # Exactly one native locator, taken from whichever one config/models.yaml sets.
    # The raw ``base_url`` field is empty when the config names a ``resource``
    # (the default), and an empty locator crashes the Messages container at
    # startup; the invoke then fails with a 424 "session did not become ready".
    resource = (getattr(cfg.foundry, "resource", "") or "").strip()
    base_url = (getattr(cfg.foundry, "base_url", "") or "").strip()
    if not resource and not base_url:
        raise ValueError("config/models.yaml must set foundry.resource or foundry.base_url")
    locator = (
        {"ANTHROPIC_FOUNDRY_BASE_URL": base_url.rstrip("/")}
        if base_url
        else {"ANTHROPIC_FOUNDRY_RESOURCE": resource}
    )
    env: dict[str, str] = {
        "ANTHROPIC_MODEL": model.deployment,
        **locator,
        "FOUNDRY_PROJECT_ENDPOINT": project_endpoint(),
        **(environment_variables or {}),
    }
    if Path(source_dir).name == "fsi-claude-hosted" and env["ANTHROPIC_MODEL"] == model.deployment:
        env["FSI_CLAUDE_MODEL_ID"] = model.model_id or model.deployment
    owns_client = client is None
    client = client or project_client(
        allow_preview=rai_config is not None or egress_policy is not None
    )
    try:
        code = zip_source(source_dir)
        definition = HostedAgentDefinition(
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
                **({"rai_config": rai_config} if rai_config is not None else {}),
                **({"egress_policy": egress_policy} if egress_policy is not None else {}),
        )
        fingerprint = _fingerprint({
            "definition": definition, "description": description,
            "code_sha256": hashlib.sha256(code).hexdigest(),
        })
        version = _matching_version(
            client.agents.list_versions, fingerprint, agent_name=agent_name(suffix),
        )
        if version is not None:
            return version
        return client.agents.create_version_from_code(
            agent_name(suffix), definition=definition,
            code=_NamedZipStream(code),
            metadata=_metadata(fingerprint),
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


def activate_agent(suffix: str, version: str, client: Any = None) -> Any:
    """Pin the Responses endpoint to one specific prompt or hosted version.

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


def run_hosted_agent(
    suffix: str,
    prompt: str,
    *,
    client: Any = None,
    max_output_tokens: int = AGENT_RUN_MAX_OUTPUT_TOKENS,
) -> str:
    """Invoke a hosted agent.

    Both prompt and hosted agents use ``get_openai_client(agent_name=...)``,
    targeting ``/agents/{name}/endpoint/protocols/openai/responses``. The
    request carries ``max_output_tokens``; the container keeps its own limits.
    """
    owns_client = client is None
    client = client or project_client()
    try:
        with client.get_openai_client(agent_name=agent_name(suffix)) as oai:
            return oai.responses.create(input=prompt, max_output_tokens=max_output_tokens).output_text
    finally:
        if owns_client:
            client.close()


# Preserve existing notebook imports while sharing the current endpoint path.
activate_hosted_agent = activate_agent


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
    "SkillProvisioningError",
    "WORKSHOP_PREFIX",
    "activate_agent",
    "activate_hosted_agent",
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
    "run_hosted_agent",
    "toolbox_mcp_tool",
    "toolbox_mcp_url",
    "zip_source",
    "wait_for_skill",
    "wait_for_hosted_agent",
    "hosted_agent_identity",
]

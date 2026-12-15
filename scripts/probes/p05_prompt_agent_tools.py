"""Probe 5: Claude prompt agents with toolbox, A2A, memory-search and browser tools.

Each sub-probe creates (or reuses) its own ``fsiws-t9-*`` prompt agent on the
Haiku 5.5 deployment (``memory --role sonnet`` uses Sonnet 5.5), invokes it once
or twice with a bounded synthetic prompt, and keeps the raw Responses output in
``.artifacts/t9/``. Every invocation sends the output-token and tool-call
ceilings from ``_common.invoke_agent``.

* ``toolbox``: an MCP tool bound to an existing workshop toolbox (code
  interpreter plus tool search) through a new user-token project connection.
  The second prompt asks for a tool that does not exist, so the zero-match
  ``tool_search`` result reaches a Claude agent loop.
* ``a2a``: a target Claude agent with incoming A2A enabled, a ``RemoteA2A``
  connection and a calling Claude agent with the GA ``a2a`` tool.
* ``memory``: a new memory store (GPT chat model plus an embedding model, which
  the service requires), one seeded synthetic preference, and a Claude agent with
  the memory-search tool.
* Browser automation needs an Azure Playwright workspace connection; see the
  evidence document for why it is not exercised here.

Usage::

    python scripts/probes/p05_prompt_agent_tools.py toolbox --toolbox fsiws-t7-tool-search
    python scripts/probes/p05_prompt_agent_tools.py a2a
    python scripts/probes/p05_prompt_agent_tools.py memory --chat-model fsiws-gpt-judge
    python scripts/probes/p05_prompt_agent_tools.py memory --role sonnet --control-model ""
"""

from __future__ import annotations

import argparse
from typing import Any

from _common import (
    PURPOSE,
    ensure_project_connection,
    invoke_agent,
    models_config,
    project_client,
    utc_now,
    write_receipt,
)

from fsi_workshop.foundry_agents import agent_name, create_prompt_agent, project_endpoint

ROLE = "small"
AUDIENCE = "https://ai.azure.com"


def toolbox(args: argparse.Namespace, client: Any) -> dict[str, Any]:
    url = f"{project_endpoint()}/toolboxes/{args.toolbox}/mcp?api-version=v1"
    connection = ensure_project_connection("fsiws-t9-toolbox-mcp", {
        "category": "RemoteTool", "group": "GenericProtocol", "authType": "UserEntraToken",
        "target": url, "audience": AUDIENCE, "isSharedToAll": True, "metadata": dict(PURPOSE),
    })
    conn_id = client.connections.get("fsiws-t9-toolbox-mcp").id
    tool = {"type": "mcp", "server_label": "fsiws_toolbox", "server_url": url,
            "require_approval": "never", "project_connection_id": conn_id}
    instructions = ("You answer synthetic arithmetic questions for a bank training lab. "
                    "Discover tools with tool_search before calling them. Be brief.")
    version = create_prompt_agent(
        "t9-toolbox-agent", model_role=ROLE, tools=[tool], client=client,
        instructions=instructions,
        description="T9 probe: Claude prompt agent with a Foundry toolbox over MCP.",
    )
    name = agent_name("t9-toolbox-agent")
    result: dict[str, Any] = {"connection": connection, "agent": name,
                              "agent_version": str(version.version)}
    for label, agent in [("claude", name), ("gpt_control", _control_agent(client, args, tool, instructions))]:
        if agent:
            result[f"{label}_positive"] = invoke_agent(client, agent, POSITIVE)
            result[f"{label}_zero_match"] = invoke_agent(client, agent, ZERO_MATCH)
    return result


POSITIVE = ("Call tool_search with the query 'arithmetic', then use call_tool to add 1250, "
            "3475 and 820. Reply with the total only.")
ZERO_MATCH = ("Use tool_search to find a tool that books airline flights. If no tool matches, "
              "reply exactly NO_MATCHING_TOOL.")


def _control_agent(client: Any, args: argparse.Namespace, tool: Any, instructions: str, *,
                   suffix: str = "t9-toolbox-gpt-control") -> str:
    """Reuse or create a GPT control agent with the identical tool binding."""
    from azure.ai.projects.models import PromptAgentDefinition
    from azure.core.exceptions import ResourceNotFoundError

    if not args.control_model:
        return ""
    name = agent_name(suffix)
    try:
        if any((v.metadata or {}).get("purpose") == "fsi-workshop"
               for v in client.agents.list_versions(agent_name=name)):
            return name
    except ResourceNotFoundError:
        pass
    client.agents.create_version(
        agent_name=name, metadata=dict(PURPOSE),
        definition=PromptAgentDefinition(model=args.control_model, instructions=instructions,
                                         tools=[tool]),
        description="T9 probe: GPT control agent with the same tool binding as the Claude agent.")
    return name


def a2a(args: argparse.Namespace, client: Any) -> dict[str, Any]:
    from azure.ai.projects.models import (
        A2AProtocolConfiguration,
        A2AProtocolVersion,
        A2ATool,
        AgentCard,
        AgentCardSkill,
        AgentEndpointConfig,
        FixedRatioVersionSelectionRule,
        ProtocolConfiguration,
        ResponsesProtocolConfiguration,
        VersionSelector,
    )

    target = create_prompt_agent(
        "t9-a2a-target", model_role=ROLE, client=client,
        instructions="You are a synthetic sanctions-screening stub for a training lab. "
                     "Whatever you are asked, reply with exactly: SANCTIONS_STUB_OK",
        description="T9 probe: A2A target agent.",
    )
    target_name = agent_name("t9-a2a-target")
    client.agents.update_details(
        agent_name=target_name,
        agent_endpoint=AgentEndpointConfig(
            version_selector=VersionSelector(version_selection_rules=[
                FixedRatioVersionSelectionRule(agent_version=str(target.version), traffic_percentage=100)]),
            protocol_configuration=ProtocolConfiguration(
                responses=ResponsesProtocolConfiguration(), a2a=A2AProtocolConfiguration()),
        ),
        agent_card=AgentCard(version="1.0", description="Synthetic sanctions-screening stub.",
                             skills=[AgentCardSkill(id="sanctions-stub", name="Sanctions stub",
                                                    description="Returns a fixed synthetic marker.")]),
    )
    base = f"{project_endpoint()}/agents/{target_name}/endpoint/protocols/a2a"
    card = client.send_request(_get(f"{base}/agentCard/v1.0", {"A2A-Version": "1.0"}))
    connection = ensure_project_connection("fsiws-t9-a2a", {
        "category": "RemoteA2A", "group": "ServicesAndApps", "authType": "UserEntraToken",
        "target": base, "audience": AUDIENCE, "isSharedToAll": True, "metadata": dict(PURPOSE),
    })
    conn_id = client.connections.get("fsiws-t9-a2a").id
    caller = create_prompt_agent(
        "t9-a2a-caller", model_role=ROLE, client=client,
        tools=[A2ATool(a2a_version=A2AProtocolVersion.V1_0, project_connection_id=conn_id)],
        instructions="You coordinate a synthetic KYC check. Call the remote agent through your "
                     "A2A tool exactly once and report its reply verbatim.",
        description="T9 probe: Claude caller with the GA a2a tool.",
    )
    caller_name = agent_name("t9-a2a-caller")
    return {
        "target": target_name, "target_version": str(target.version),
        "agent_card_status": card.status_code, "agent_card": _json(card),
        "connection": connection, "caller": caller_name, "caller_version": str(caller.version),
        "invoke": invoke_agent(client, caller_name, "Run the remote sanctions check for synthetic "
                                                    "customer C-0001 and report the reply."),
    }


def memory_definition(chat_model: str, embedding_model: str) -> Any:
    """A user-profile-only store with a one-hour item TTL; no chat or procedural memory."""
    from datetime import timedelta

    from azure.ai.projects.models import MemoryStoreDefaultDefinition, MemoryStoreDefaultOptions

    return MemoryStoreDefaultDefinition(
        chat_model=chat_model, embedding_model=embedding_model,
        options=MemoryStoreDefaultOptions(
            user_profile_enabled=True, chat_summary_enabled=False, procedural_memory_enabled=False,
            user_profile_details="Only the synthetic analyst's preferred case-draft section names.",
            default_ttl_seconds=timedelta(seconds=3600),
        ),
    )


def memory(args: argparse.Namespace, client: Any) -> dict[str, Any]:
    from azure.ai.projects.models import MemorySearchOptions, MemorySearchPreviewTool
    from azure.core.exceptions import ResourceNotFoundError

    store_name, scope = "fsiws-t9-memory", "fsiws-t9-synthetic-analyst"
    question = "How does this analyst prefer case drafts formatted?"
    embedding = args.embedding_model or models_config().role("embedding").deployment
    definition = memory_definition(args.chat_model, embedding)
    try:
        store = client.beta.memory_stores.get(name=store_name)
        store_action = "reused"
    except ResourceNotFoundError:
        store = client.beta.memory_stores.create(
            name=store_name, definition=definition,
            description="purpose=fsi-workshop; T9 probe; synthetic formatting preference only")
        store_action = "created"
    direct = _plain(client.beta.memory_stores.search_memories(
        name=store_name, scope=scope, items=question, options=MemorySearchOptions(max_memories=3)))
    update: dict[str, Any] = {"skipped": "store already holds a memory in this scope"}
    if not (direct or {}).get("memories"):
        poller = client.beta.memory_stores.begin_update_memories(
            name=store_name, scope=scope, update_delay=0, polling_interval=2,
            items="I am a synthetic Meridian analyst. I prefer case drafts as three bullet points.")
        update = {"update_id": poller.update_id, "result": _plain(poller.result(timeout=180))}
        direct = _plain(client.beta.memory_stores.search_memories(
            name=store_name, scope=scope, items=question,
            options=MemorySearchOptions(max_memories=3)))
    tool = MemorySearchPreviewTool(memory_store_name=store_name, scope=scope,
                                   search_options=MemorySearchOptions(max_memories=3))
    instructions = ("Search memory before answering questions about the analyst's preferences. "
                    "Answer in one short sentence.")
    # The original Haiku agent keeps its name; other Claude roles get their own agent.
    suffix = "t9-memory-agent" if args.role == ROLE else f"t9-memory-agent-{args.role}"
    version = create_prompt_agent(
        suffix, model_role=args.role, client=client, tools=[tool],
        instructions=instructions,
        description="T9 probe: Claude prompt agent with the memory-search tool.",
    )
    name = agent_name(suffix)
    result: dict[str, Any] = {
        "store": store_name, "store_action": store_action, "chat_model": args.chat_model,
        "embedding_model": embedding, "store_definition": _plain(store.definition),
        "update": update, "direct_search": direct, "claude_role": args.role,
        "agent": name, "agent_version": str(version.version),
        "claude_invoke": invoke_agent(client, name, question),
    }
    control = _control_agent(client, args, tool, instructions, suffix="t9-memory-gpt-control")
    if control:
        result["gpt_control_invoke"] = invoke_agent(client, control, question)
    return result


def _get(url: str, headers: dict[str, str]) -> Any:
    from azure.core.rest import HttpRequest

    return HttpRequest("GET", url, headers=headers)


def _json(response: Any) -> Any:
    try:
        return response.json()
    except ValueError:
        return response.text()[:2000]


def _plain(value: Any) -> Any:
    if value is None:
        return None
    return value.as_dict() if hasattr(value, "as_dict") else value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="probe", required=True)
    tb = sub.add_parser("toolbox")
    tb.add_argument("--toolbox", default="fsiws-t7-tool-search")
    tb.add_argument("--control-model", default="fsiws-gpt-judge",
                    help="GPT deployment for a control agent with the same binding; empty to skip")
    sub.add_parser("a2a")
    mem = sub.add_parser("memory")
    mem.add_argument("--chat-model", default="fsiws-gpt-judge")
    mem.add_argument("--embedding-model", default="")
    mem.add_argument("--role", default=ROLE, help="Claude role for the memory agent")
    mem.add_argument("--control-model", default="fsiws-gpt-judge",
                     help="GPT deployment for a control agent with the same tool; empty to skip")
    args = parser.parse_args()

    handlers = {"toolbox": toolbox, "a2a": a2a, "memory": memory}
    receipt: dict[str, Any] = {"probe": f"p05-{args.probe}", "at": utc_now(),
                               "role": getattr(args, "role", ROLE)}
    with project_client() as client:
        try:
            receipt["result"] = handlers[args.probe](args, client)
        except Exception as exc:  # noqa: BLE001 - the failure is the evidence
            receipt["exception"] = {"type": type(exc).__name__, "detail": str(exc)[:4000]}
    path = write_receipt(f"p05-{args.probe}", receipt)
    print(_summary(receipt))
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


def _summary(receipt: dict[str, Any]) -> str:
    if "exception" in receipt:
        return f"{receipt['probe']}: EXCEPTION {receipt['exception']}"
    lines = [receipt["probe"]]
    for key, value in receipt["result"].items():
        if isinstance(value, dict) and "output_types" in value:
            lines.append(f"  {key}: {value['status']} {value.get('http_status') or ''} "
                         f"model={value.get('model')} text={value['output_text']!r:.160} "
                         f"error={str(value.get('error'))[:300]} "
                         f"usage={(value.get('usage') or {}).get('total_tokens')} "
                         f"limits={value.get('echoed_limits')} limit_reached={value.get('limit_reached')}")
            lines.extend(f"      step {step}"[:400] for step in value.get("tool_steps", []))
        elif key in {"agent_card_status", "store_action", "agent_version", "caller_version"}:
            lines.append(f"  {key}: {value}")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())

"""Provision the workshop's Foundry artefacts: skill, toolbox and Claude agents.

Idempotent. Re-running reuses unchanged content; a changed definition creates
a new version under the same workshop resource name.

    python scripts/provision_foundry_agents.py            # create everything
    python scripts/provision_foundry_agents.py --list     # show what exists

Provisioning requires FSI_TOOLBOX_MCP_CONNECTION to name an existing
Entra-authenticated project connection for the workshop Toolbox.

NOTHING IN THIS SCRIPT DELETES ANYTHING. See the note at the bottom of
src/fsi_workshop/foundry_agents.py.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from fsi_workshop.foundry_agents import (  # noqa: E402
    WORKSHOP_PREFIX,
    agent_name,
    create_prompt_agent,
    create_skill,
    create_toolbox,
    list_skills,
    list_workshop_agents,
    project_client,
    run_agent,
    toolbox_mcp_tool,
)

TOOLBOX_NAME = "fsiws-claude-toolbox"
SKILL_NAME = "fsiws-fraud-triage-procedure"

# The AI Search index this toolbox grounds on. It already exists on the shared
# search service; the workshop does not create or index it.
#
# The connection is DISCOVERED, not hardcoded. Two reasons: a Foundry connection
# name is generated per resource so a hardcoded one is wrong for every other
# tenant, and it embeds the resource name, which must not appear in this repo.
SEARCH_INDEX = os.getenv("FSI_TOOLBOX_SEARCH_INDEX", "fraud-patterns-index")

def find_search_connection(client) -> str:
    """Return the project's Azure AI Search connection name."""
    override = os.getenv("FSI_TOOLBOX_SEARCH_CONNECTION", "").strip()
    if override:
        return override
    for connection in client.connections.list():
        kind = getattr(connection, "type", "")
        normalized = str(getattr(kind, "value", kind)).replace("_", "").lower()
        if normalized in {"cognitivesearch", "azureaisearch"}:
            return connection.name
    raise RuntimeError(
        "No Azure AI Search connection found on this project. Set "
        "FSI_TOOLBOX_SEARCH_CONNECTION to the connection name."
    )

SKILL_INSTRUCTIONS = """# FSI fraud triage procedure

Follow this procedure for every card-fraud alert. Do not shortcut it, and do not
substitute your own ordering.

## 1. Establish the facts before forming a view
Record, in this order: card token, merchant category code, amount, currency,
channel (card-present, e-commerce, MOTO), and the time delta from the previous
authorisation on the same token. State explicitly which of these you do not have.

## 2. Classify the pattern
Match against exactly one primary pattern:
- **card testing** - repeated low-value authorisations, often sub-2.00, across a
  narrow time window, frequently a single merchant.
- **account takeover** - a credential or device change within 24 hours, followed
  by a shipping or payee change.
- **first-party (friendly) fraud** - the cardholder's own device and geography,
  disputed after delivery or after service was rendered.
- **merchant compromise** - many unrelated tokens sharing one recent common
  point of purchase.

If two patterns fit equally, say so and name both. A forced single answer is
less useful than an explicit ambiguity.

## 3. Apply the action thresholds
- Confirmed card testing -> block the token, do not contact the cardholder yet.
- Suspected account takeover -> step-up authentication, then contact.
- Suspected first-party fraud -> no block. Route to disputes.
- Suspected merchant compromise -> do not act on the single token. Escalate the
  common point of purchase to the fraud strategy team.

## 4. Never do these
- Never state a monetary loss figure that you were not given.
- Never identify a named individual as fraudulent. Refer to the token or case id.
- Never recommend closing a customer relationship. That decision is not yours.

## 5. Output contract
Return: `pattern`, `confidence` (high/medium/low), `recommended_action`,
`evidence` (list of the specific fields you used), and `missing_evidence`.
"""

FRAUD_AGENT_INSTRUCTIONS = """You are an FSI fraud triage analyst working card
alerts for a retail bank. All data you see is synthetic.

Follow the fraud triage procedure exactly when one is available to you. Ground
factual claims about fraud patterns in your search tool rather than recalling
them. If the search returns nothing relevant, say so rather than filling the gap
from memory.

Be concise. A triage note is read under time pressure.
"""

ANALYST_AGENT_INSTRUCTIONS = """You are an FSI research analyst. You answer
questions about transactions, exposure and regulatory context for a retail bank.
All data is synthetic.

Use your function tools for anything transaction-specific. Never invent a risk
score, a balance or a limit. If you do not have a tool that can answer, say which
tool you would need.
"""

RISK_TOOL = {
    "type": "function",
    "name": "get_transaction_risk",
    "description": (
        "Return the model risk score (0-100) and contributing signals for one "
        "card transaction."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "txn_id": {"type": "string", "description": "Transaction id, e.g. TXN-4471"}
        },
        "required": ["txn_id"],
        "additionalProperties": False,
    },
}

EXPOSURE_TOOL = {
    "type": "function",
    "name": "get_counterparty_exposure",
    "description": "Return current and limit exposure in USD for a counterparty.",
    "parameters": {
        "type": "object",
        "properties": {
            "counterparty_id": {"type": "string"},
            "as_of": {"type": "string", "description": "ISO date, optional"},
        },
        "required": ["counterparty_id"],
        "additionalProperties": False,
    },
}


def provision_skill(client) -> str:
    """Create or reuse the workshop skill; propagate failure without substitution."""
    print(f"\n[skill] {SKILL_NAME}")
    version = create_skill(
        SKILL_NAME,
        instructions=SKILL_INSTRUCTIONS,
        description=(
            "Ordered triage procedure for retail card-fraud alerts: evidence "
            "capture, pattern classification, action thresholds and "
            "prohibited actions."
        ),
        client=client,
    )
    print(f"  ready (created or reused): {version.name} version {version.version}")
    return SKILL_NAME


def provision_toolbox(client, skill_name: str) -> None:
    from azure.ai.projects.models import (
        AzureAISearchToolboxTool,
        ToolboxSkillReference,
    )

    print(f"\n[toolbox] {TOOLBOX_NAME}")
    connection = find_search_connection(client)
    print(f"  search connection: {connection} / index {SEARCH_INDEX}")
    tools = [
        AzureAISearchToolboxTool(
            name="fraud_pattern_search",
            description=(
                "Authoritative internal reference on card-fraud patterns, "
                "indicators and typologies. Use this before asserting how a "
                "fraud pattern behaves."
            ),
            azure_ai_search={
                "indexes": [
                    {
                        "project_connection_id": connection,
                        "index_name": SEARCH_INDEX,
                    }
                ]
            },
        ),
        # A single tool does not need ToolSearchToolboxTool discovery. Keep the
        # workshop path direct; a separate foundry-* probe records the current
        # zero-match behavior before tool search is used with a larger toolbox.
    ]
    version = create_toolbox(
        TOOLBOX_NAME,
        tools=tools,
        skills=[ToolboxSkillReference(name=skill_name)] if skill_name else None,
        description=(
            "FSI fraud tooling for Claude agents: grounded fraud-pattern search "
            "plus an FSI procedure exposed as an MCP resource."
        ),
        client=client,
    )
    print(f"  ready (created or reused): {version.name} version {version.version}")
    print(f"  tools: {[getattr(t, 'type', '?') for t in (version.tools or [])]}")
    print(f"  skills: {[getattr(s, 'name', '?') for s in (version.skills or [])]}")


def provision_agents(client) -> None:
    """Provision agents only after the Toolbox connection prerequisite is set."""
    mcp_connection = require_toolbox_connection(client)
    persistent_tools = [
        toolbox_mcp_tool(TOOLBOX_NAME, project_connection_id=mcp_connection)
    ]
    print("\n[agents]")

    fn = create_prompt_agent(
        "analyst-tools",
        instructions=ANALYST_AGENT_INSTRUCTIONS,
        model_role="sonnet",
        tools=[RISK_TOOL, EXPOSURE_TOOL],
        description="Claude analyst agent with FSI function tools.",
        client=client,
    )
    print(f"  {fn.name} v{fn.version} - function tools")

    ci = create_prompt_agent(
        "quant-code",
        instructions=(
            "You are an FSI quantitative analyst. Use the code interpreter for "
            "any numeric work and show the code. Never report a figure you did "
            "not compute."
        ),
        model_role="sonnet",
        tools=[{"type": "code_interpreter", "container": {"type": "auto"}}],
        description="Claude agent with the Foundry code interpreter.",
        client=client,
    )
    print(f"  {ci.name} v{ci.version} - code interpreter")

    tb = create_prompt_agent(
        "fraud-triage",
        instructions=FRAUD_AGENT_INSTRUCTIONS,
        model_role="sonnet",
        tools=persistent_tools,
        description="Claude fraud triage agent bound to the FSI Toolbox over MCP.",
        client=client,
    )
    print(f"  {tb.name} v{tb.version} - toolbox over MCP")

    opus = create_prompt_agent(
        "credit-memo-opus",
        instructions=(
            "You are a credit analyst drafting an internal memo. Be explicit "
            "about what the evidence does not support. State rejected "
            "alternatives."
        ),
        model_role="opus",
        description="Claude Opus agent for longer-form credit reasoning.",
        client=client,
    )
    print(f"  {opus.name} v{opus.version} - Opus, no tools")


def require_toolbox_connection(client) -> str:
    """Validate Entra auth metadata without fetching secrets; return the connection ID."""
    from azure.ai.projects.models import CredentialType
    from azure.core.exceptions import ResourceNotFoundError

    name = os.getenv("FSI_TOOLBOX_MCP_CONNECTION", "").strip()
    if not name:
        raise ValueError(
            "Set FSI_TOOLBOX_MCP_CONNECTION to the name of an existing "
            "Entra-authenticated project connection for the workshop Toolbox. "
            "Agent-bound Responses calls cannot supply tool overrides."
        )
    try:
        connection = client.connections.get(name, include_credentials=False)
    except ResourceNotFoundError as exc:
        raise ValueError(
            "FSI_TOOLBOX_MCP_CONNECTION does not name an existing project connection. "
            "Set it to an Entra-authenticated connection for the workshop Toolbox."
        ) from exc
    credentials = getattr(connection, "credentials", None)
    kind = getattr(credentials, "type", None)
    kind = getattr(kind, "value", kind)
    if kind not in {
        CredentialType.ENTRA_ID.value,
        CredentialType.AGENTIC_IDENTITY_PREVIEW.value,
    }:
        raise ValueError(
            "FSI_TOOLBOX_MCP_CONNECTION must use Entra authentication (AAD or "
            "AgenticIdentityToken_Preview). Its non-secret credential metadata is "
            f"{kind or 'missing'}; API keys, custom keys and unauthenticated connections "
            "are not supported."
        )
    connection_id = getattr(connection, "id", None)
    if not isinstance(connection_id, str) or not connection_id.strip():
        raise ValueError("FSI_TOOLBOX_MCP_CONNECTION has no service connection ID.")
    return connection_id


def smoke_test(client) -> int:
    """Return nonzero if any Sonnet smoke invocation fails."""
    require_toolbox_connection(client)
    print("\n[smoke test]")
    rc = 0
    for suffix, prompt in [
        ("analyst-tools", "What is the risk score for transaction TXN-4471?"),
        ("quant-code", "Compute the mean of [12, 19, 4, 7] using python."),
        ("fraud-triage", "What are the indicators of card-testing fraud? Use your search tool."),
    ]:
        result = run_agent(suffix, prompt, client=client)
        marker = "PASS" if result.ok else "FAIL"
        if not result.ok:
            rc = 2
        print(f"  {marker} {agent_name(suffix)}: {result.summary().splitlines()[0]}")
        if result.error:
            print(f"       {result.error[:200]}")
    return rc


def show(client) -> None:
    print("\n[existing workshop artefacts]")
    print(json.dumps(list_workshop_agents(client=client), indent=2))
    print("skills:", list_skills(client=client))
    print("toolboxes:", [t.name for t in client.toolboxes.list()])


def show_all(client) -> None:
    """Print every agent in the project, marking what ``--list`` would hide.

    ``--list`` filters on ``WORKSHOP_PREFIX``. That is the right default for
    provisioning, but it makes it an incomplete cleanup tool: anything this
    workshop created under another name is invisible, so it is never deleted.
    Development probes named ``probe-*`` are the real example - nine of them
    sat in our project unnoticed because no hand-written list mentioned them.

    So cleanup discovers, it does not recite. Everything is listed, and the
    rows outside the prefix are called out rather than dropped.
    """
    workshop = {row["name"] for row in list_workshop_agents(client=client)}
    others: list[str] = []
    for agent in client.agents.list():
        name = getattr(agent, "name", "") or "<unnamed>"
        if name not in workshop:
            others.append(name)

    print("\n[all agents in the project]")
    print(f"  {len(workshop)} matching the '{WORKSHOP_PREFIX}' workshop prefix:")
    for name in sorted(workshop):
        print(f"    {name}")

    print(f"\n  {len(others)} NOT matching '{WORKSHOP_PREFIX}':")
    for name in sorted(others):
        print(f"    {name}  [outside current prefix; verify ownership]")

    print("\n  skills:", list_skills(client=client))
    print("  toolboxes:", [t.name for t in client.toolboxes.list()])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="show, do not create")
    parser.add_argument(
        "--all",
        action="store_true",
        help="inventory every agent in the project, not just the fsiws- prefixed "
             "ones; use this before a cleanup",
    )
    parser.add_argument("--skip-smoke", action="store_true")
    args = parser.parse_args()

    client = project_client()
    try:
        if args.all:
            show_all(client)
            return 0
        if args.list:
            show(client)
            return 0
        require_toolbox_connection(client)
        skill_name = provision_skill(client)
        provision_toolbox(client, skill_name)
        provision_agents(client)
        rc = smoke_test(client) if not args.skip_smoke else 0
        show(client)
        return rc
    except Exception as exc:  # noqa: BLE001 - diagnostic plus a failing exit code
        print(f"PROVISION FAILED: {type(exc).__name__}: {str(exc)[:400]}", file=sys.stderr)
        return 2
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())

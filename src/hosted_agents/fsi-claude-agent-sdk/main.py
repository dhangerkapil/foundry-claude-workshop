"""Example analyst agent: the Claude Agent SDK, hosted inside Microsoft Foundry.

This is the sibling of ../fsi-claude-hosted/. Same example task, same two skills, same
Foundry hosting - a different layer owns the loop.

    fsi-claude-hosted      raw Anthropic Messages API. You write the tool loop,
                           you write progressive disclosure, you see every step.

    fsi-claude-agent-sdk   the Claude Agent SDK. The harness owns the loop, the
                           skill discovery, the tool permissions and the subagents.
                           You write a query and read a stream.

Deploy both. The comparison is the lab.

A CORRECTION WORTH READING
--------------------------
The obvious conclusion about this container is that it cannot exist. Searching
`claude-agent-sdk` for how it launches turns up `shutil.which("claude")`,
`~/.npm-global/bin/claude` and `~/node_modules/.bin/claude` - all npm paths - and a
`remote_build` container is a Python image with pip and no Node. So: cannot work.

Wrong. The wheel ships `_bundled/claude`, a self-contained ~250 MB binary. The PATH
search is the fallback for a developer's own CLI, not the primary mechanism. `pip
install claude-agent-sdk` is sufficient, which is why the official Foundry sample
at `foundry-samples/.../bring-your-own/invocations/claude-agent-sdk` lists it in
requirements.txt with `runtime: python_3_13` and no Node step.

The lesson is not about Node. It is that reading half a source file and stopping at
the first plausible conclusion produces a confident, wrong answer - and in a
workshop that answer gets repeated by everyone in the room.

AUTHENTICATION
--------------
`CLAUDE_CODE_USE_FOUNDRY=1` puts the bundled Claude Code runtime in native Foundry
mode: it calls `ANTHROPIC_FOUNDRY_RESOURCE` (derived below from the injected
`FOUNDRY_PROJECT_ENDPOINT`) and authenticates with the container's managed
identity, refreshing its own tokens. No `ANTHROPIC_API_KEY`, no
`ANTHROPIC_AUTH_TOKEN`, and no static token that dies an hour into a workshop.

The three `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU}_MODEL` variables are pinned to
deployment names, because the harness asks for each tier by name and its own
defaults are model ids, not deployments.

That identity still needs a data-plane role on the AI resource. Foundry creates the
identity; it does not grant it access to your models. See notebook 36.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from azure.ai.agentserver.responses import (
    CreateResponse,
    ResponseContext,
    ResponsesAgentServerHost,
    TextResponse,
)
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    create_sdk_mcp_server,
    query,
    tool,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("fsi-claude-agent-sdk")

# Derive the resource from the project endpoint so the container fails at startup
# with a clear message if the endpoint is not injected, rather than at first
# request with an auth error.
PROJECT_ENDPOINT = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
RESOURCE = urlparse(PROJECT_ENDPOINT).netloc.split(".")[0]
# The runtime treats the two locators as mutually exclusive: keep exactly one.
if os.environ.get("ANTHROPIC_FOUNDRY_BASE_URL"):
    os.environ.pop("ANTHROPIC_FOUNDRY_RESOURCE", None)
else:
    os.environ.setdefault("ANTHROPIC_FOUNDRY_RESOURCE", RESOURCE)
os.environ.setdefault("CLAUDE_CODE_USE_FOUNDRY", "1")
# Pin every tier the harness may ask for to a deployment that exists. Override in
# the agent definition when your deployment names differ.
os.environ.setdefault("ANTHROPIC_DEFAULT_OPUS_MODEL", "claude-opus-5-5")
os.environ.setdefault("ANTHROPIC_DEFAULT_SONNET_MODEL", "claude-sonnet-5-5")
os.environ.setdefault("ANTHROPIC_DEFAULT_HAIKU_MODEL", "claude-haiku-5-5")
# Static-token variables from the old setup override native Foundry mode. The
# runtime reads ANTHROPIC_FOUNDRY_AUTH_TOKEN before the managed identity.
for _stale in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
               "ANTHROPIC_FOUNDRY_API_KEY", "ANTHROPIC_FOUNDRY_AUTH_TOKEN",
               "ANTHROPIC_SMALL_FAST_MODEL"):
    os.environ.pop(_stale, None)

MODEL = os.environ["ANTHROPIC_MODEL"]
# THE PATH THAT MATTERS. Project-scope skills are discovered at
# `.claude/skills/<name>/SKILL.md` - NOT `skills/<name>/SKILL.md`. Getting this
# wrong is silent: the agent starts, the tools work, and it answers the question
# from general knowledge while every Skill call returns "Unknown skill". Verified
# by string-extracting the discovery paths out of the bundled CLI binary.
SKILLS_DIR = Path(__file__).parent / ".claude" / "skills"

# Same synthetic example data as the sibling container, so the two are comparable.
CUSTOMERS: dict[str, dict[str, Any]] = {
    "CUS-4471": {
        "name": "Meridian Freight Ltd", "segment": "commercial", "risk_rating": "medium",
        "kyc_refreshed": "2025-11-02", "pep_match": False, "sanctions_match": False,
        "account_age_days": 2190,
    },
    "CUS-8890": {
        "name": "Delta Holdings SA", "segment": "commercial", "risk_rating": "high",
        "kyc_refreshed": "2023-04-18", "pep_match": True, "sanctions_match": False,
        "account_age_days": 141,
    },
}

# One row per transaction, kept as a table so the structuring pattern in CUS-8890
# is visible at a glance: five payments at 96-99% of the 10,000 EUR threshold,
# four of them to the same UAE counterparty, inside four days.
_TX_FIELDS = ("date", "amount", "currency", "counterparty", "country", "channel")
_TX_ROWS: dict[str, list[tuple[Any, ...]]] = {
    "CUS-4471": [
        ("2026-01-04", 48200.00, "GBP", "Ashford Logistics", "GB", "faster-payments"),
        ("2026-01-11", 51100.00, "GBP", "Ashford Logistics", "GB", "faster-payments"),
        ("2026-01-18", 49750.00, "GBP", "Ashford Logistics", "GB", "faster-payments"),
    ],
    "CUS-8890": [
        ("2026-01-06", 9800.00, "EUR", "Vantage Trading FZE", "AE", "swift"),
        ("2026-01-06", 9750.00, "EUR", "Vantage Trading FZE", "AE", "swift"),
        ("2026-01-07", 9900.00, "EUR", "Vantage Trading FZE", "AE", "swift"),
        ("2026-01-07", 9600.00, "EUR", "Orion Metals Sarl", "LU", "swift"),
        ("2026-01-09", 9850.00, "EUR", "Vantage Trading FZE", "AE", "swift"),
    ],
}

TRANSACTIONS: dict[str, list[dict[str, Any]]] = {
    customer: [dict(zip(_TX_FIELDS, row, strict=True)) for row in rows]
    for customer, rows in _TX_ROWS.items()
}


# --------------------------------------------------------------------------
# Tools. Note what is NOT here compared with the sibling container: no manual
# tool loop, no tool_result plumbing, and no load_skill tool. The SDK runs the
# loop and discovers skills from the filesystem itself.
# --------------------------------------------------------------------------
@tool("lookup_customer", "Retrieve KYC and risk profile for a customer identifier.",
      {"customer_id": str})
async def lookup_customer(args: dict[str, Any]) -> dict[str, Any]:
    record = CUSTOMERS.get(args.get("customer_id", ""))
    payload = record or {"error": "unknown customer_id", "known": sorted(CUSTOMERS)}
    return {"content": [{"type": "text", "text": json.dumps(payload)}]}


@tool("get_transactions", "Retrieve recent transactions for a customer identifier.",
      {"customer_id": str})
async def get_transactions(args: dict[str, Any]) -> dict[str, Any]:
    rows = TRANSACTIONS.get(args.get("customer_id", ""))
    payload = (
        {"count": len(rows), "transactions": rows}
        if rows is not None
        else {"error": "unknown customer_id", "known": sorted(TRANSACTIONS)}
    )
    return {"content": [{"type": "text", "text": json.dumps(payload)}]}


fsi_tools = create_sdk_mcp_server(
    name="fsi", version="1.0.0", tools=[lookup_customer, get_transactions]
)

SYSTEM_PROMPT = (
    "You are an FSI analyst assistant running inside Microsoft Foundry for a "
    "financial institution.\n\n"
    "Ground every factual claim about a customer in a tool result. Never invent an "
    "account, a balance or a screening outcome. If a tool returns an error, say so "
    "plainly rather than working around it.\n\n"
    "You have skills installed for surveillance triage and credit memos. Use the "
    "relevant one and follow its output format exactly."
)


def agent_options() -> ClaudeAgentOptions:
    """Build the SDK options.

    Two settings decide whether your skills are used, and both fail silently.

    1. ``setting_sources=["project"]``. Without it the SDK does not read the
       working directory for project-scoped configuration at all.
    2. The skills must be on disk at ``<cwd>/.claude/skills/<name>/SKILL.md``.
       A plain ``skills/`` directory is not scanned.

    Get either wrong and there is no error. The agent runs, the tools work, and it
    answers from general knowledge in a convincing shape. The only tell is that the
    mandated output format is missing - which is why the smoke test asserts on
    format markers rather than on HTTP 200.

    ``skills="all"`` then loads everything found. Naming them in a list is the
    safer choice once you have more skills than you want active.
    """
    return ClaudeAgentOptions(
        model=MODEL,
        system_prompt=SYSTEM_PROMPT,
        cwd=str(Path(__file__).parent),
        setting_sources=["project"],
        skills="all",
        mcp_servers={"fsi": fsi_tools},
        allowed_tools=["mcp__fsi__lookup_customer", "mcp__fsi__get_transactions", "Skill"],
        # dontAsk: there is no human at a terminal to approve a tool call. The
        # safety boundary is allowed_tools above - the agent can read two domain
        # lookups and nothing else. It has no shell, no file write, no network.
        permission_mode="dontAsk",
        # Bounded run: turns, spend per session and output tokens per response.
        max_turns=12,
        max_budget_usd=0.12,
        env={"CLAUDE_CODE_MAX_OUTPUT_TOKENS": "4096"},
    )


async def run_agent_sdk(prompt: str) -> str:
    """Run one turn and return only what the assistant said.

    The stream carries more than the answer. Tool results come back as
    ``UserMessage``, and a ``Skill`` call returns the entire SKILL.md body that
    way. Concatenating every text block in the stream therefore dumps the whole
    procedure into the reply - it scores full marks on a format check while being
    unusable. Filter to ``AssistantMessage``, and prefer ``ResultMessage.result``,
    which is the harness's own view of the final answer.
    """
    assistant_text: list[str] = []
    final: str | None = None
    tools_used: list[str] = []

    async for message in query(prompt=prompt, options=agent_options()):
        if isinstance(message, ResultMessage):
            final = (message.result or "").strip() or None
            log.info(
                "result turns=%s cost_usd=%s error=%s",
                message.num_turns, message.total_cost_usd, message.is_error,
            )
            continue
        if not isinstance(message, AssistantMessage):
            continue
        for block in message.content or []:
            text = getattr(block, "text", None)
            if text:
                assistant_text.append(text)
            name = getattr(block, "name", None)
            if name:
                tools_used.append(name)

    if tools_used:
        log.info("tools called: %s", ", ".join(tools_used))
    return final or "\n".join(assistant_text).strip() or "(no text returned)"


app = ResponsesAgentServerHost()


@app.response_handler
async def handle(request: CreateResponse, context: ResponseContext, _cancel: asyncio.Event):
    prompt = await context.get_input_text() or "Introduce yourself and list your skills."
    answer = await run_agent_sdk(prompt)
    return TextResponse(context, request, text=answer)


if __name__ == "__main__":
    found = sorted(p.parent.name for p in SKILLS_DIR.glob("*/SKILL.md"))
    log.info("starting fsi-claude-agent-sdk model=%s skills_on_disk=%s", MODEL, found)
    app.run()

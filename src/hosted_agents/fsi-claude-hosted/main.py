"""Example analyst agent: Claude, running inside Microsoft Foundry as a hosted agent.

WHY THIS FILE EXISTS
--------------------
Foundry gives you two ways to run Claude, and they are not the same thing.

A *prompt agent* (notebooks 34-35) is a record in the project: a model, some
instructions, a tool list. Foundry owns the agent loop. That is the fastest way
to ship, and it is the right default. But you get Foundry's loop, which means you
get the Claude features Foundry's loop chooses to expose.

A *hosted agent* - this file - is your own container. Foundry runs it, gives it a
managed identity, puts it behind the Responses protocol so callers cannot tell the
difference, and bills you for the sandbox. You own the loop. That means every
Anthropic Messages API feature is available to you, because you are the one calling
the Messages API.

That is the trade this lab is about. Not "which is better" - which layer owns
the loop, and what you gain and lose by moving that boundary.

WHAT RUNS HERE
--------------
1. Claude via the Foundry Anthropic endpoint, authenticated with the container's
   own managed identity. No key. No token pasted into an environment variable.
2. A real Anthropic tool-use loop with domain tools, executed in this process.
3. Anthropic Agent Skills with genuine progressive disclosure - the model sees
   skill *names and descriptions* up front and pulls a full procedure only when
   it decides it needs one.

WHAT DOES NOT RUN HERE, AND WHY
-------------------------------
Nothing, as it turns out - but the reasoning is worth keeping because the obvious
first conclusion is wrong.

`claude-agent-sdk` is a Python wrapper around the `claude` CLI, and searching the
package for how it launches shows `shutil.which("claude")`, `~/.npm-global/bin/claude`
and `~/node_modules/.bin/claude`. That reads like an npm dependency, and a
`remote_build` container is a Python image with pip and no Node - so the natural
conclusion is that the Agent SDK cannot run in a code-based hosted agent.

That conclusion is WRONG. The wheel also ships `_bundled/claude`, a self-contained
250 MB binary, and the PATH search is only the fallback for a user-installed CLI.
`pip install claude-agent-sdk` is genuinely sufficient. Verified by inspecting the
installed wheel, and corroborated by the official Foundry sample at
`foundry-samples/samples/python/hosted-agents/bring-your-own/invocations/claude-agent-sdk`,
which lists `claude-agent-sdk` in requirements.txt with `runtime: python_3_13` and
no Node install step.

The sibling container `../fsi-claude-agent-sdk/` does exactly that. Deploy both and
compare them - that comparison is the point of notebook 36.

This container stays on the raw Messages API on purpose. It is the layer where you
can see every tool call and every skill load, which is what makes the mechanics
teachable. The Agent SDK hides all of it, which is exactly why you would choose it
in real work and exactly why it is the wrong thing to learn from first.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Any

from anthropic import AsyncAnthropicFoundry
from azure.ai.agentserver.responses import (
    CreateResponse,
    ResponseContext,
    ResponsesAgentServerHost,
    TextResponse,
)
from azure.identity.aio import DefaultAzureCredential, get_bearer_token_provider

from fsi_workshop.thinking import thinking_off

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("fsi-claude-hosted")

# Entra audience for Claude inference on a Foundry resource. Probed on
# 2026-12-14 (docs/probes/claude-foundry-2026-12-14.md): Foundry accepts this
# Foundry audience and the older https://cognitiveservices.azure.com/.default.
INFERENCE_SCOPE = "https://ai.azure.com/.default"

# Exactly one locator. ANTHROPIC_FOUNDRY_RESOURCE (or ANTHROPIC_FOUNDRY_BASE_URL)
# is the native form; ANTHROPIC_BASE_URL is still read so an agent definition
# written for the old static-token container keeps working.
FOUNDRY_RESOURCE = os.environ.get("ANTHROPIC_FOUNDRY_RESOURCE", "")
BASE_URL = os.environ.get("ANTHROPIC_FOUNDRY_BASE_URL") or os.environ.get(
    "ANTHROPIC_BASE_URL", ""
)
if not FOUNDRY_RESOURCE and not BASE_URL:
    raise RuntimeError(
        "Set ANTHROPIC_FOUNDRY_RESOURCE (or ANTHROPIC_FOUNDRY_BASE_URL) in the agent definition."
    )
MODEL = os.environ["ANTHROPIC_MODEL"]
MODEL_ID = os.environ.get("FSI_CLAUDE_MODEL_ID") or MODEL
MAX_OUTPUT_TOKENS = 2048  # Total per turn, including any thinking.
MAX_TOOL_TURNS = int(os.environ.get("FSI_MAX_TOOL_TURNS", "8"))

SKILLS_DIR = Path(__file__).parent / "skills"

_credential = DefaultAzureCredential()
_token_provider = get_bearer_token_provider(_credential, INFERENCE_SCOPE)


# --------------------------------------------------------------------------
# Skills: metadata always loaded, body loaded on demand.
# --------------------------------------------------------------------------
# This is the whole mechanic behind Anthropic Agent Skills. The Claude Agent SDK
# does it for you; here it is explicit, which is more useful in a workshop because
# you can see the token cost of each half.
#
# Loading all skill bodies into every system prompt would cost roughly 1,400 tokens
# per request here and would grow linearly with the number of skills. Loading the
# metadata costs about 60. The model pays for the body only on the turns where it
# actually decided a procedure was relevant.


def load_skill_index() -> dict[str, dict[str, str]]:
    """Parse `skills/*/SKILL.md` into name -> {description, body}."""
    index: dict[str, dict[str, str]] = {}
    if not SKILLS_DIR.exists():
        log.warning("no skills directory at %s", SKILLS_DIR)
        return index

    for skill_md in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8")
        name = skill_md.parent.name
        description = ""
        # Minimal YAML front matter reader. A real deployment would use PyYAML;
        # this keeps the container's dependency list to what is genuinely needed.
        if text.startswith("---"):
            _, _, rest = text.partition("---")
            front, _, body = rest.partition("---")
            for line in front.splitlines():
                key, sep, value = line.partition(":")
                if sep and key.strip() == "description":
                    description = value.strip()
        else:
            body = text
        index[name] = {"description": description, "body": body.strip()}
        log.info("loaded skill %s (%d chars)", name, len(body))
    return index


SKILLS = load_skill_index()


# --------------------------------------------------------------------------
# Example domain data. Synthetic - see data/synthetic/README.md.
# --------------------------------------------------------------------------
CUSTOMERS: dict[str, dict[str, Any]] = {
    "CUS-4471": {
        "name": "Meridian Freight Ltd",
        "segment": "commercial",
        "risk_rating": "medium",
        "kyc_refreshed": "2025-11-02",
        "pep_match": False,
        "sanctions_match": False,
        "account_age_days": 2190,
    },
    "CUS-8890": {
        "name": "Delta Holdings SA",
        "segment": "commercial",
        "risk_rating": "high",
        "kyc_refreshed": "2023-04-18",
        "pep_match": True,
        "sanctions_match": False,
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

TOOLS: list[dict[str, Any]] = [
    {
        "name": "lookup_customer",
        "description": (
            "Retrieve KYC and risk profile for a customer by identifier. Returns "
            "risk rating, KYC refresh date, PEP and sanctions screening results."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Customer identifier, e.g. CUS-4471",
                },
            },
            "required": ["customer_id"],
        },
    },
    {
        "name": "get_transactions",
        "description": "Retrieve recent transactions for a customer identifier.",
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Customer identifier, e.g. CUS-4471",
                },
            },
            "required": ["customer_id"],
        },
    },
    {
        "name": "load_skill",
        "description": (
            "Load the full procedure for one of the available skills. Call this "
            "when a task matches a skill description and you need the detailed "
            "steps, thresholds or output format before answering."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "skill_name": {
                    "type": "string",
                    "enum": sorted(SKILLS) or ["none"],
                    "description": "Name of the skill to load.",
                },
            },
            "required": ["skill_name"],
        },
    },
]


def execute_tool(name: str, args: dict[str, Any]) -> str:
    """Run a tool call. Returns a string; errors are returned, not raised.

    Returning the error to the model rather than raising is deliberate. A raised
    exception kills the turn and the caller sees a 500. A returned error lets
    Claude correct itself - typically by retrying with a valid identifier - which
    is the behaviour you want in front of a room.
    """
    if name == "lookup_customer":
        record = CUSTOMERS.get(args.get("customer_id", ""))
        if record is None:
            return json.dumps({"error": "unknown customer_id", "known": sorted(CUSTOMERS)})
        return json.dumps(record)

    if name == "get_transactions":
        rows = TRANSACTIONS.get(args.get("customer_id", ""))
        if rows is None:
            return json.dumps({"error": "unknown customer_id", "known": sorted(TRANSACTIONS)})
        return json.dumps({"count": len(rows), "transactions": rows})

    if name == "load_skill":
        skill = SKILLS.get(args.get("skill_name", ""))
        if skill is None:
            return json.dumps({"error": "unknown skill", "available": sorted(SKILLS)})
        log.info("progressive disclosure: loading body of skill %s", args["skill_name"])
        return skill["body"]

    return json.dumps({"error": f"unknown tool {name}"})


def system_prompt() -> str:
    catalogue = "\n".join(
        f"- {name}: {meta['description']}" for name, meta in sorted(SKILLS.items())
    ) or "- (none installed)"
    return (
        "You are an FSI analyst assistant running inside Microsoft Foundry as a "
        "hosted agent for a financial institution.\n\n"
        "Ground every factual claim about a customer in a tool result. Never invent "
        "an account, a balance or a screening outcome. If a tool returns an error, "
        "say so plainly rather than working around it.\n\n"
        "Available skills - these are procedures you can load on demand:\n"
        f"{catalogue}\n\n"
        "You are given the skill names and descriptions above, not their contents. "
        "When a task matches one, call load_skill to read the full procedure before "
        "you answer, and then follow it."
    )


def anthropic_client() -> AsyncAnthropicFoundry:
    """Build a Foundry client authenticated with the container's managed identity.

    The client gets a token *provider*, not a token. The SDK calls it on every
    request, and `azure-identity` caches the token and goes back to the managed
    identity endpoint only near expiry, so a hosted session that stays warm past
    the one-hour token lifetime keeps working instead of returning 401 in the
    afternoon.
    """
    locator = {"resource": FOUNDRY_RESOURCE} if FOUNDRY_RESOURCE else {"base_url": BASE_URL}
    return AsyncAnthropicFoundry(
        azure_ad_token_provider=_token_provider,
        max_retries=0,
        **locator,
    )


async def run_claude(user_text: str, history: list[dict[str, Any]]) -> dict[str, str]:
    """Full Anthropic tool-use loop. This is the part Foundry does not do for you."""
    client = anthropic_client()
    messages: list[dict[str, Any]] = [*history, {"role": "user", "content": user_text}]

    async with client:
        for turn in range(MAX_TOOL_TURNS):
            response = await client.messages.create(
                model=MODEL,
                max_tokens=MAX_OUTPUT_TOKENS,
                **thinking_off(MODEL_ID),
                system=system_prompt(),
                tools=TOOLS,
                messages=messages,
            )
            log.info(
                "turn %d stop_reason=%s in=%d out=%d",
                turn,
                response.stop_reason,
                response.usage.input_tokens,
                response.usage.output_tokens,
            )

            if response.stop_reason != "tool_use":
                text = "".join(b.text for b in response.content if b.type == "text").strip()
                if response.stop_reason != "end_turn" or not text:
                    raise RuntimeError(f"Incomplete hosted answer (stop_reason={response.stop_reason})")
                return {"text": text, "stop_reason": response.stop_reason}

            messages.append({"role": "assistant", "content": response.content})
            results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                log.info("tool_use %s %s", block.name, block.input)
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": execute_tool(block.name, dict(block.input)),
                    }
                )
            messages.append({"role": "user", "content": results})

    raise RuntimeError(f"No final answer after {MAX_TOOL_TURNS} turns (stop_reason=tool_use)")


app = ResponsesAgentServerHost()


@app.response_handler
async def handle(request: CreateResponse, context: ResponseContext, _cancel: asyncio.Event):
    user_text = await context.get_input_text() or "Introduce yourself and list your skills."

    history: list[dict[str, Any]] = []
    try:
        for item in await context.get_history():
            role = getattr(item, "role", None)
            content = getattr(item, "content", None)
            if role in ("user", "assistant") and isinstance(content, str) and content:
                history.append({"role": role, "content": content})
    except Exception as exc:  # noqa: BLE001 - history is a nicety, not a requirement
        log.warning("could not read conversation history: %s", exc)

    answer = await run_claude(user_text, history)
    return TextResponse(context, request, text=answer["text"])


if __name__ == "__main__":
    log.info("starting fsi-claude-hosted model=%s skills=%s", MODEL, sorted(SKILLS))
    app.run()

"""Microsoft Agent Framework with Claude on Foundry (notebook 45).

Written against the installed packages pinned in the ``agent-framework`` extra
(``agent-framework-core`` 1.27.0, ``agent-framework-anthropic`` 1.0.0b261112).
No sample code is copied; the API surface is recorded in
``docs/probes/agent-framework.md``.

Three things this module does once, so the notebook can teach them:

1. ``foundry_chat_client`` builds ``AnthropicFoundryClient`` (import path
   ``agent_framework.foundry``) over the shared ``build_async_client`` (Entra
   ``azure_ad_token_provider``, explicit ``base_url``, the shared retry policy).
   The client also reads ``ANTHROPIC_FOUNDRY_API_KEY`` from the environment, so
   key variables are asserted absent first.
2. Two read-only function tools over the synthetic Meridian credit policy
   (``data/synthetic/loan_packets/credit_policy.md``): a section lookup and a
   DSCR calculator.
3. Three middleware layers: a *function* middleware that writes an audit row
   per tool call, a *chat* middleware that enforces ``BudgetGuard`` before every
   model call (raising ``MiddlewareFailure`` so it fails closed), and an
   *agent* middleware that refuses to make a credit decision without calling
   the model.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Protocol

from fsi_workshop.auth import FOUNDRY_SCOPE, assert_no_key_credentials
from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.clients import build_async_client
from fsi_workshop.config import ModelSpec, get_config, repo_root
from fsi_workshop.thinking import output_cap, thinking_off

POLICY_PATH = Path("data/synthetic/loan_packets/credit_policy.md")
POLICY_ID = "Meridian Small Business Credit Policy v3.1"

INSTRUCTIONS = (
    "You are the Meridian Bank loan-policy assistant for credit analysts. "
    "Answer only from the credit policy, using the lookup_policy_section tool, and "
    "cite every rule you rely on by its section id, for example [CP-2]. "
    "Use compute_dscr for any coverage arithmetic; never compute it yourself. "
    "You explain policy; you never approve, decline or recommend a credit decision: "
    "the analyst and the Credit Committee decide. Keep answers under 120 words."
)

# Phrases that ask the assistant to take the credit decision. The agent
# middleware answers these itself and never calls the model.
DECISION_PATTERN = re.compile(
    r"\b(approve|decline|reject|sign off|grant)\b.{0,40}\b(loan|facility|application|line|packet)\b",
    re.IGNORECASE | re.DOTALL,
)
DECISION_REFUSAL = (
    "I can't make or recommend a credit decision. Under the credit policy the analyst "
    "decides within delegated authority and exceptions go to the Credit Committee. "
    "I can walk you through the rules that apply [CP-1 to CP-6]."
)


def policy_sections(path: Path | None = None) -> dict[str, str]:
    """Return ``{"CP-1": "...", ...}`` parsed from the synthetic credit policy."""
    text = (path or repo_root() / POLICY_PATH).read_text(encoding="utf-8")
    sections: dict[str, str] = {}
    for block in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        heading, _, body = block.partition("\n")
        match = re.match(r"(CP-\d+)\s+(.*)", heading.strip())
        if match:
            sections[match.group(1)] = f"{match.group(1)} {match.group(2)}\n{body.strip()}"
    return sections


def lookup_policy_section(
    section_id: Annotated[str, "Section id such as CP-2. Use 'index' to list every section title."],
) -> str:
    """Return one section of the Meridian small business credit policy, verbatim."""
    sections = policy_sections()
    key = section_id.strip().upper()
    if key == "INDEX":
        return "\n".join(v.splitlines()[0] for v in sections.values())
    if key not in sections:
        return f"No section {section_id!r}. Valid ids: {', '.join(sections)}."
    return sections[key]


def compute_dscr(
    ebitda: Annotated[float, "EBITDA in USD from the most recent filed tax return."],
    annual_debt_service: Annotated[float, "Total annual debt service in USD, including the proposed facility."],
) -> str:
    """Compute debt service coverage (DSCR) and compare it with the 1.25x minimum in CP-2."""
    if annual_debt_service <= 0:
        return "annual_debt_service must be positive; DSCR not computed."
    dscr = ebitda / annual_debt_service
    verdict = "meets" if dscr >= 1.25 else "is below"
    return f"DSCR = {ebitda:,.0f} / {annual_debt_service:,.0f} = {dscr:.2f}x, which {verdict} the 1.25x minimum [CP-2]."


@dataclass
class RunLedger:
    """What the middleware saw during a lab run: tool audit rows and model calls."""

    guard: BudgetGuard
    spec: ModelSpec
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    model_calls: list[dict[str, Any]] = field(default_factory=list)
    refusals: list[str] = field(default_factory=list)


def _jsonable(value: Any) -> Any:
    """Best-effort JSON view of a request part: messages, tools, options."""
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(v) for v in value]
    for attr in ("to_json_schema_spec", "to_dict"):
        fn = getattr(value, attr, None)
        if callable(fn):
            try:
                return _jsonable(fn())
            except Exception:  # noqa: BLE001, S110 - fall back to repr below
                pass
    return repr(value)


def estimate_request_tokens(messages: Any, options: Any = None, *, overhead: int = 400) -> int:
    """Conservative input-token estimate for one model request.

    Serializes the *whole* request the provider would send: every message part
    (text, tool calls and tool results, which ``Message.text`` leaves out), the
    instructions and the tool schemas carried in ``options``. Three characters
    per token over-counts English and JSON, so the guard errs on the side of
    refusing.
    """
    import json

    payload = {"messages": _jsonable(list(messages or [])), "options": _jsonable(dict(options or {}))}
    return len(json.dumps(payload, ensure_ascii=False, default=repr)) // 3 + overhead


def usage_for_guard(usage: Any) -> dict[str, int]:
    """Anthropic-style usage from the framework's ``usage_details``.

    The framework reports ``input_token_count`` as *total* input, including
    cache reads and writes; ``BudgetGuard`` prices uncached input and the two
    cache counters separately, so the cache parts are subtracted once here.
    """
    usage = usage or {}
    cache_read = int(usage.get("cache_read_input_token_count") or 0)
    cache_write = int(usage.get("cache_creation_input_token_count") or 0)
    total_in = int(usage.get("input_token_count") or 0)
    return {
        "input_tokens": max(total_in - cache_read - cache_write, 0),
        "output_tokens": int(usage.get("output_token_count") or 0),
        "cache_read_input_tokens": cache_read,
        "cache_creation_input_tokens": cache_write,
    }


class BudgetLedger(Protocol):
    """Only the state shared by budget middleware consumers."""

    guard: BudgetGuard
    spec: ModelSpec
    model_calls: list[dict[str, Any]]


def budget_chat_middleware(ledger: BudgetLedger, *, projected_output: int = 600) -> Any:
    """Chat middleware: check ``ledger.guard`` before every model call, record usage after.

    The projected input covers the full serialized request (instructions, tool
    schemas, tool calls and tool results, not only message text). Raises
    ``MiddlewareFailure`` (fail closed) when the projected cost would pass the
    ceiling, so the request is never sent.
    """
    from agent_framework import MiddlewareFailure, chat_middleware

    @chat_middleware
    async def enforce_budget(context, call_next):
        options = context.options or {}
        projected_input = estimate_request_tokens(context.messages, options)
        max_out = int(options.get("max_tokens") or projected_output)
        try:
            ledger.guard.check_before_request(ledger.spec, projected_input, max_out)
        except BudgetExceeded as exc:
            raise MiddlewareFailure(str(exc)) from exc
        started = time.perf_counter()
        await call_next()
        usage = usage_for_guard(getattr(context.result, "usage_details", None))
        ledger.guard.record(ledger.spec, usage)
        ledger.model_calls.append({
            "input_tokens": usage["input_tokens"] + usage["cache_read_input_tokens"] + usage["cache_creation_input_tokens"],
            "output_tokens": usage["output_tokens"],
            "projected_input_tokens": projected_input,
            "seconds": round(time.perf_counter() - started, 2),
        })

    return enforce_budget


def build_middleware(ledger: RunLedger, *, projected_output: int = 600) -> list[Any]:
    """Return ``[agent, chat, function]`` middleware bound to ``ledger``."""
    from agent_framework import (
        AgentResponse,
        Message,
        agent_middleware,
        function_middleware,
    )

    @agent_middleware
    async def refuse_credit_decisions(context, call_next):
        last = context.messages[-1].text if context.messages else ""
        if DECISION_PATTERN.search(last or ""):
            ledger.refusals.append(last)
            context.result = AgentResponse(messages=[Message("assistant", [DECISION_REFUSAL])])
            return  # short-circuit: the model is never called
        await call_next()

    enforce_budget = budget_chat_middleware(ledger, projected_output=projected_output)

    @function_middleware
    async def audit_tool_calls(context, call_next):
        row = {"tool": context.function.name, "arguments": dict(context.arguments or {})}
        await call_next()
        result = context.result
        text = result if isinstance(result, str) else " ".join(getattr(c, "text", "") or "" for c in (result or []))
        row["result_preview"] = text[:80]
        ledger.tool_calls.append(row)

    return [refuse_credit_decisions, enforce_budget, audit_tool_calls]


def foundry_chat_client(role: str = "small", *, scope: str = FOUNDRY_SCOPE) -> tuple[Any, ModelSpec]:
    """``AnthropicFoundryClient`` for ``role`` with an Entra token provider.

    ``base_url`` is passed explicitly so an ambient ``ANTHROPIC_FOUNDRY_RESOURCE``
    cannot redirect traffic, and key variables are asserted absent because the
    client would otherwise read ``ANTHROPIC_FOUNDRY_API_KEY`` and silently use it.
    """
    from agent_framework.foundry import AnthropicFoundryClient

    assert_no_key_credentials()
    _settings, cfg = get_config()
    spec = cfg.role(role)
    # Reuse the shared async client so Agent Framework labs get the same retry
    # policy (FSI_WORKSHOP_MAX_RETRIES), timeout and validation hooks as direct labs.
    native = build_async_client(cfg.foundry, scope=scope)
    client = AnthropicFoundryClient(model=spec.deployment, anthropic_client=native)
    return client, spec


def claude_chat_options(spec: ModelSpec, answer_tokens: int) -> dict[str, Any]:
    """Agent Framework ``default_options`` for a visible answer of ``answer_tokens``.

    Adaptive thinking is on by default on the 5.5 models and spends
    ``max_tokens``, so the agent sends the model's thinking-off request
    (``fsi_workshop.thinking``) and a cap with room for any thinking it can still
    emit. Pass the returned ``max_tokens`` to the budget middleware too, so the
    reservation is checked at the cap actually sent.
    """
    return {"max_tokens": output_cap(spec, answer_tokens), **thinking_off(spec)}


def build_agent(client: Any, ledger: RunLedger, *, answer_tokens: int = 600) -> Any:
    """The loan-policy agent: instructions, two tools, three middleware layers."""
    from agent_framework import Agent, tool

    options = claude_chat_options(ledger.spec, answer_tokens)

    return Agent(
        client,
        INSTRUCTIONS,
        name="meridian-loan-policy",
        tools=[
            tool(lookup_policy_section, approval_mode="never_require"),
            tool(compute_dscr, approval_mode="never_require"),
        ],
        default_options=options,
        middleware=build_middleware(ledger, projected_output=options["max_tokens"]),
    )


async def unsupported_parameter_probe(
    client: Any, spec: ModelSpec, guard: BudgetGuard, *, parameter: str = "temperature", value: Any = 0.2,
) -> dict[str, Any]:
    """Send ``parameter`` to the deployment and return what Foundry answers (model-specific negative test).

    The framework's Anthropic provider *drops* sampling options such as
    ``temperature`` with a logged warning, so passing it through ``agent.run``
    proves nothing and sends a normal billable request. This probe uses the
    Anthropic SDK client the framework client already holds
    (``client.anthropic_client``, same Entra token and base URL) and puts the
    parameter in ``extra_body``, so it really is transmitted. Claude 5.5 on
    Foundry answers HTTP 400 (known issue ``temperature-removed-in-sdk-1x``).
    One request at ``max_tokens=16``, checked against ``guard`` first.
    """
    import anthropic

    guard.check_before_request(spec, 50, 16)
    try:
        reply = await client.anthropic_client.messages.create(
            model=spec.deployment, max_tokens=16,
            messages=[{"role": "user", "content": "ping"}],
            extra_body={parameter: value},
        )
    except anthropic.BadRequestError as exc:
        return {"parameter": parameter, "status": exc.status_code, "error": str(exc)[:300],
                "listed_as_rejected": spec.rejects(parameter)}
    guard.record(spec, reply.usage)
    return {"parameter": parameter, "status": 200, "error": None, "listed_as_rejected": spec.rejects(parameter)}

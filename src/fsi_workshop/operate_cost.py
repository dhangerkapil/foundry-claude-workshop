"""Bounded Messages calls and transparent cost arithmetic for notebooks 60/61.

Prices are configured estimates, not an invoice. Auto needs a verified pool before send.
BudgetGuard holds conservative reservations for every attempt, including failures.
"""
from __future__ import annotations

import json
import math
from typing import Any, cast

from fsi_workshop.budget import BudgetGuard, OtpmPacer, estimate_usd
from fsi_workshop.config import ModelSpec, repo_root
from fsi_workshop.thinking import output_cap, thinking_off

MAX_PROMPT_BYTES = 4000
PROJECTED_INPUT = 4096
ROUTER_CLAUDE_MODELS = frozenset({"claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"})


def answer_status(stop_reason: str | None) -> str:
    """Label completeness without treating another stop reason as a full answer."""
    if stop_reason == "end_turn":
        return "complete"
    if stop_reason == "max_tokens":
        return "truncated"
    return f"stopped: {stop_reason}"


def load_estate() -> list[dict[str, Any]]:
    """Read shared synthetic D08 without sending owner details to the model."""
    rows = [json.loads(line) for line in (
        repo_root() / "data/synthetic/agent_estate_cost.jsonl"
    ).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows or any(row.get("synthetic") is not True for row in rows):
        raise ValueError("D08 must contain only labelled synthetic data")
    return rows


def cost_per_case(*, input_tokens: int, output_tokens: int, input_rate: float,
                  output_rate: float, cases: int, fixed_cost_usd: float = 0.0) -> float:
    """USD per case: token costs plus explicit infrastructure/other fixed costs."""
    for name, value in (("input_tokens", input_tokens), ("output_tokens", output_tokens),
                        ("cases", cases)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a nonnegative integer")
    if cases == 0:
        raise ValueError("cost per case is undefined with zero cases")
    for rate in (input_rate, output_rate, fixed_cost_usd):
        if not math.isfinite(rate) or rate < 0:
            raise ValueError("rates and fixed cost must be finite and nonnegative")
    return ((input_tokens * input_rate + output_tokens * output_rate) / 1_000_000
            + fixed_cost_usd) / cases


def estate_cost_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Recompute D08 costs from token counts and that dataset's price assumptions."""
    result = []
    for row in rows:
        cases = row["usage"]["cases"]
        per_case = sum(cost_per_case(
            input_tokens=m["input_tokens"], output_tokens=m["output_tokens"],
            input_rate=m["input_usd_per_mtok"], output_rate=m["output_usd_per_mtok"],
            cases=cases,
        ) for m in row["models"])
        result.append({"agent_id": row["agent_id"], "cases": cases,
                       "token_cost_usd": round(per_case * cases, 4),
                       "cost_per_case_usd": round(per_case, 6),
                       "monthly_budget_usd": row["budget"]["monthly_usd"],
                       "source": "synthetic D08 token-only estimate"})
    return result


def eligible_router_deployments(deployments: list[dict[str, Any]]) -> list[str]:
    """Filter same-resource ARM inventory using the documented Claude 5.5 pool.

    Caller supplies one resource's inventory. Eligibility is necessary, not proof
    of capacity or a successful route. Version 1 alone is not sufficient.
    """
    eligible = []
    for deployment in deployments:
        props = deployment.get("properties", {})
        model = props.get("model", {})
        if (str(model.get("version")) == "1"
                and model.get("format") == "Anthropic"
                and model.get("name") in ROUTER_CLAUDE_MODELS
                and deployment.get("sku", {}).get("name") == "GlobalStandard"
                and props.get("provisioningState") == "Succeeded"):
            eligible.append(deployment["name"])
    return eligible


def bounded_message(client: Any, model_spec: ModelSpec, prompt: str, guard: BudgetGuard,
                    *, answer_tokens: int = 128, model_name: str | None = None,
                    route_prices: dict[str, ModelSpec] | None = None,
                    verified_router_models: frozenset[str] | None = None,
                    **negative_parameters: Any) -> dict[str, Any]:
    """Send one short text call with no implicit retries.

    Use build_client(max_retries=0). The guard reserves worst-case spend before
    transmission and never releases it, even on an ambiguous failure. Actual
    response cost is reported separately; do not also call guard.record().
    Router callers must supply the COMPLETE eligible same-resource model pool
    from a fresh trusted inventory (not merely the configured workshop roles).
    This assertion must be revalidated when deployments change; a caller that
    cannot establish it must not call Auto. Callers also provide a price map and
    a model_spec whose input/output rates bound every allowed route.
    The allowlisted negative probe uses extra_body because the SDK excludes
    unsupported sampling fields from its Python method signature.
    The default is the short answer used in lab 61 and the parameter probes.
    Lab 60 requests more space for its two-sentence interpretation. Reserve
    the same thinking-aware, OTPM-limited cap that goes on the wire.
    """
    if getattr(client, "max_retries", None) != 0:
        raise ValueError("disable SDK retries so each attempt is budgeted")
    if not prompt or len(prompt.encode("utf-8")) > MAX_PROMPT_BYTES:
        raise ValueError("prompt must be 1..4000 UTF-8 bytes")
    if set(negative_parameters) - {"temperature"}:
        raise ValueError("only the documented temperature negative probe is allowed")
    cap = OtpmPacer.cap(model_spec, output_cap(model_spec, answer_tokens))

    def valid_price(spec: ModelSpec) -> bool:
        rates = (spec.input_cost_per_mtok, spec.output_cost_per_mtok,
                 spec.cache_write_cost_per_mtok, spec.cache_read_cost_per_mtok,
                 spec.data_zone_uplift)
        return (all(math.isfinite(rate) and rate >= 0 for rate in rates)
                and spec.input_cost_per_mtok > 0 and spec.output_cost_per_mtok > 0
                and math.isfinite(estimate_usd(spec, PROJECTED_INPUT, cap))
                and estimate_usd(spec, PROJECTED_INPUT, cap) > 0)

    if not valid_price(model_spec):
        raise ValueError("configure nonzero model prices before making a request")
    requested = model_name or model_spec.deployment
    if requested == "auto":
        if not route_prices:
            raise ValueError("Auto requires an explicit response-model price allowlist")
        if not verified_router_models or set(route_prices) != set(verified_router_models):
            raise ValueError("Auto requires the complete verified eligible pool, all priced")
        for spec in route_prices.values():
            if (not valid_price(spec)
                    or estimate_usd(spec, PROJECTED_INPUT, cap)
                    > estimate_usd(model_spec, PROJECTED_INPUT, cap)):
                raise ValueError("router reservation must cover every allowed route")
    elif requested != model_spec.deployment:
        raise ValueError("direct request must use its configured deployment")
    guard.check_before_request(model_spec, PROJECTED_INPUT, cap)
    guard.usage.requests += 1
    guard.usage.usd += estimate_usd(model_spec, PROJECTED_INPUT, cap)
    message = client.messages.create(
        model=requested, max_tokens=cap,
        messages=[{"role": "user", "content": prompt}],
        extra_body=negative_parameters or None,
        **thinking_off(model_spec),
    )
    selected = message.model
    if requested == "auto":
        if selected not in (route_prices or {}):
            raise ValueError("router returned an unpriced model; cost is unknown, stop")
        # The auto branch above requires a nonempty price allowlist.
        priced_spec = cast(dict[str, ModelSpec], route_prices)[selected]
    else:
        if selected not in {model_spec.deployment, model_spec.model_id}:
            raise ValueError("response model differs from configured deployment; stop")
        priced_spec = model_spec
    usage = message.usage
    inputs, outputs = usage.input_tokens, usage.output_tokens
    write = getattr(usage, "cache_creation_input_tokens", 0) or 0
    read = getattr(usage, "cache_read_input_tokens", 0) or 0
    cost = estimate_usd(priced_spec, inputs, outputs, write, read)
    if inputs + write + read > PROJECTED_INPUT or outputs > cap:
        raise RuntimeError("usage exceeded the reservation assumptions; stop the run")
    return {"selected_model": selected, "input_tokens": inputs, "output_tokens": outputs,
            "cache_write_tokens": write, "cache_read_tokens": read,
            "estimated_usd": round(cost, 8),
            "text": "".join(block.text for block in message.content if block.type == "text"),
            "stop_reason": message.stop_reason}

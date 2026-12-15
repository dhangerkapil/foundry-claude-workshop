"""AI Gateway (Azure API Management) governance in front of Claude, for notebook 59.

Everything here is local and deterministic: it builds APIM policy XML for an
Anthropic Messages route and mirrors what those policies would decide over the
synthetic D08 agent estate. It never calls APIM. The XML follows the documented
`llm-token-limit`, `llm-emit-token-metric` and `authentication-managed-identity`
policies; it has not been imported into a live gateway by this workshop (see the
notebook's evidence note).

REJECTED: deriving token quotas from a single list price, because agents mix
models; the quota here is the token count at which the agent's own observed
price mix reaches its monthly USD budget.
"""

from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Any
from xml.sax.saxutils import quoteattr

REPO_ROOT = Path(__file__).resolve().parents[2]
ESTATE_PATH = REPO_ROOT / "data" / "synthetic" / "agent_estate_cost.jsonl"
ANSWER_KEY_PATH = REPO_ROOT / "data" / "synthetic" / "agent_estate_cost_answer_key.json"

QUOTA_PERIODS = ("Hourly", "Daily", "Weekly", "Monthly", "Yearly")
COGNITIVE_SERVICES_AUDIENCE = "https://cognitiveservices.azure.com"
MAX_METRIC_DIMENSIONS = 5  # APIM limit for llm-emit-token-metric
_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{0,63}$")


def load_estate(path: Path = ESTATE_PATH) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [r.get("agent_id") for r in rows]
    if len(ids) != len(set(ids)) or not all(ids):
        raise ValueError("agent estate has missing or duplicate agent_id values")
    return rows


def load_answer_key(path: Path = ANSWER_KEY_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _is_claude(model: dict[str, Any]) -> bool:
    return str(model.get("provider", "")).startswith("Anthropic") or str(model.get("deployment", "")).startswith("claude-")


def agent_quota(row: dict[str, Any]) -> dict[str, Any]:
    """Monthly token quota that keeps one agent inside its USD budget at its own price mix."""
    models = row.get("models") or []
    budget = float((row.get("budget") or {}).get("monthly_usd") or 0)
    if budget <= 0:
        raise ValueError(f"{row.get('agent_id')}: monthly budget must be positive")
    tokens = sum(int(m["input_tokens"]) + int(m["output_tokens"]) for m in models)
    cost = round(sum(float(m["cost_usd"]) for m in models), 2)
    if tokens <= 0 or cost <= 0:
        raise ValueError(f"{row.get('agent_id')}: no usage to price a quota from")
    quota = math.floor(budget / cost * tokens)
    return {"agent_id": row["agent_id"], "business_unit": row["business_unit"], "gateway": row.get("gateway"),
            "budget_usd": budget, "cost_usd": cost, "tokens": tokens, "quota_tokens": quota,
            "over_budget": cost > budget}


def token_limit_outcomes(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """What a per-agent monthly `llm-token-limit` would have done in the month.

    `throttled` means the gateway returns 429 once the quota is used; an agent
    that bypasses the gateway is `unenforced` even when it is over budget.
    """
    out = []
    for row in rows:
        q = agent_quota(row)
        if not q["over_budget"]:
            q["outcome"] = "within_quota"
        elif q["gateway"] == "ai_gateway":
            q["outcome"] = "throttled"
        else:
            q["outcome"] = "unenforced_bypass"
        out.append(q)
    return out


def claude_spend_outside_cost_control(rows: list[dict[str, Any]]) -> dict[str, float]:
    total = sum(float(m["cost_usd"]) for r in rows for m in r.get("models") or [])
    gap = sum(float(m["cost_usd"]) for r in rows for m in r.get("models") or []
              if _is_claude(m) and not m.get("covered_by_foundry_cost_control"))
    return {"claude_spend_not_covered_usd": round(gap, 2), "share_of_total_pct": round(100 * gap / total, 1)}


def chargeback(rows: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    """Token and cost totals per business unit, split by whether traffic went through the gateway."""
    out: dict[str, dict[str, float]] = defaultdict(lambda: {"gateway_usd": 0.0, "direct_usd": 0.0, "tokens": 0})
    for r in rows:
        key = "gateway_usd" if r.get("gateway") == "ai_gateway" else "direct_usd"
        for m in r.get("models") or []:
            out[r["business_unit"]][key] += float(m["cost_usd"])
            out[r["business_unit"]]["tokens"] += int(m["input_tokens"]) + int(m["output_tokens"])
    return {bu: {k: (round(v, 2) if k != "tokens" else int(v)) for k, v in d.items()} for bu, d in sorted(out.items())}


def messages_route_policy(*, quota_tokens: int, tokens_per_minute: int, quota_period: str = "Monthly",
                          counter_key: str = "@(context.Subscription.Id)", metric_namespace: str = "fsiws-claude",
                          dimensions: dict[str, str] | None = None, backend_id: str = "foundry-claude") -> str:
    """Inbound policy XML for an Anthropic Messages API route on an APIM v2 tier or AI Gateway.

    Refuses settings that would silently remove a control: no token-per-minute
    limit, a zero or negative quota, an unknown quota period, too many metric
    dimensions or names that are not plain identifiers.
    """
    if tokens_per_minute <= 0 or quota_tokens <= 0:
        raise ValueError("token limits must be positive: a gateway without a limit is not a control")
    if quota_period not in QUOTA_PERIODS:
        raise ValueError(f"quota_period must be one of {QUOTA_PERIODS}")
    dims = {"Subscription": "@(context.Subscription.Id)", "API": "@(context.Api.Id)", "Model": "@((string)context.Request.Body?.As<JObject>(preserveContent: true)?[\"model\"] ?? \"unknown\")"}
    dims.update(dimensions or {})
    if len(dims) > MAX_METRIC_DIMENSIONS:
        raise ValueError(f"llm-emit-token-metric accepts at most {MAX_METRIC_DIMENSIONS} dimensions")
    for name in (metric_namespace, backend_id, *dims):
        if not _NAME.match(name):
            raise ValueError(f"not a plain identifier: {name!r}")
    dim_xml = "\n".join(f"      <dimension name={quoteattr(k)} value={quoteattr(v)} />" for k, v in dims.items())
    return f"""<policies>
  <inbound>
    <base />
    <set-backend-service backend-id={quoteattr(backend_id)} />
    <authentication-managed-identity resource="{COGNITIVE_SERVICES_AUDIENCE}" />
    <llm-token-limit counter-key={quoteattr(counter_key)}
      tokens-per-minute="{tokens_per_minute}"
      token-quota="{quota_tokens}" token-quota-period="{quota_period}"
      estimate-prompt-tokens="false"
      remaining-quota-tokens-header-name="x-quota-remaining-tokens" />
    <llm-emit-token-metric namespace={quoteattr(metric_namespace)}>
{dim_xml}
    </llm-emit-token-metric>
  </inbound>
  <backend><base /></backend>
  <outbound><base /></outbound>
  <on-error><base /></on-error>
</policies>"""


def mcp_allowlist_policy(allowed_tools: list[str]) -> str:
    """Inbound policy XML for an MCP endpoint: `tools/call` only for allow-listed tool names.

    `tools/list`, `initialize` and notifications pass; any other tool call gets a
    JSON-RPC error with HTTP 403 before it reaches the MCP server.
    """
    if not allowed_tools:
        raise ValueError("an empty allow-list would deny every tool; say which tools are allowed")
    for t in allowed_tools:
        if not _NAME.match(t):
            raise ValueError(f"not a plain tool name: {t!r}")
    names = ", ".join(f'"{t}"' for t in allowed_tools)
    return f"""<policies>
  <inbound>
    <base />
    <set-variable name="rpc" value="@(context.Request.Body.As&lt;JObject&gt;(preserveContent: true))" />
    <choose>
      <when condition="@{{
        var rpc = (JObject)context.Variables[&quot;rpc&quot;];
        if ((string)rpc[&quot;method&quot;] != &quot;tools/call&quot;) {{ return false; }}
        var allowed = new [] {{ {names.replace('"', '&quot;')} }};
        return !allowed.Contains((string)rpc[&quot;params&quot;]?[&quot;name&quot;]);
      }}">
        <return-response>
          <set-status code="403" reason="Tool not allowed" />
          <set-header name="Content-Type" exists-action="override"><value>application/json</value></set-header>
          <set-body>{{"jsonrpc":"2.0","error":{{"code":-32001,"message":"tool not allowed by gateway policy"}}}}</set-body>
        </return-response>
      </when>
    </choose>
  </inbound>
  <backend><base /></backend>
  <outbound><base /></outbound>
  <on-error><base /></on-error>
</policies>"""


def mcp_decision(body: Any, allowed_tools: list[str]) -> tuple[str, str]:
    """Local mirror of `mcp_allowlist_policy`: ('allow'|'deny', reason). Fails closed on malformed calls."""
    if not isinstance(body, dict) or body.get("jsonrpc") != "2.0" or not isinstance(body.get("method"), str):
        return "deny", "malformed_jsonrpc"
    if body["method"] != "tools/call":
        return "allow", "not_a_tool_call"
    params = body.get("params")
    name = params.get("name") if isinstance(params, dict) else None
    if not isinstance(name, str) or not name:
        return "deny", "missing_tool_name"
    return ("allow", "allow_listed") if name in allowed_tools else ("deny", "tool_not_allowed")


def metric_record(usage: Any, *, model: str, business_unit: str, api: str = "anthropic-messages") -> dict[str, Any]:
    """The token metric `llm-emit-token-metric` would record for one Messages response (local mirror)."""
    i, o = int(getattr(usage, "input_tokens", 0) or 0), int(getattr(usage, "output_tokens", 0) or 0)
    return {"namespace": "fsiws-claude", "dimensions": {"API": api, "Model": model, "BusinessUnit": business_unit},
            "prompt_tokens": i, "completion_tokens": o, "total_tokens": i + o}

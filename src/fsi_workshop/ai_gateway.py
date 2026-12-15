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
from xml.sax.saxutils import escape, quoteattr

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

    Each agent has its own quota, counted against its own identity (see
    `messages_route_policy`). `throttled` means the gateway refuses that agent's
    requests with HTTP 403 once its monthly quota is used; per-minute bursts
    above `tokens-per-minute` get HTTP 429, a separate control. An agent that
    bypasses the gateway is `unenforced_bypass` even when it is over budget.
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


_AGENT_KEY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")


def messages_route_policy(*, agent_quotas: dict[str, int], tokens_per_minute: int, quota_period: str = "Monthly",
                          identity_claim: str = "azp", metric_namespace: str = "fsiws-claude",
                          dimensions: dict[str, str] | None = None, backend_id: str = "foundry-claude") -> str:
    """Inbound policy XML for an Anthropic Messages API route on an APIM v2 tier or AI Gateway.

    Each agent calls the gateway with its own Entra token. The gateway validates
    it, reads the agent's client ID from `identity_claim` (a value the agent
    cannot choose) and applies that agent's own `llm-token-limit`, counted per
    agent. A caller that is not in `agent_quotas` is refused with 403, so no
    agent shares another agent's allowance. Exhausting `tokens-per-minute`
    returns 429; exhausting the period quota returns 403.

    Refuses settings that would silently remove a control: no agents, a missing
    token-per-minute limit, a zero or negative quota, an unknown quota period, too
    many metric dimensions or names that are not plain identifiers.
    """
    if not agent_quotas:
        raise ValueError("no agent quotas: a gateway route without per-agent limits is not a control")
    if tokens_per_minute <= 0 or any(int(q) <= 0 for q in agent_quotas.values()):
        raise ValueError("token limits must be positive: a gateway without a limit is not a control")
    if quota_period not in QUOTA_PERIODS:
        raise ValueError(f"quota_period must be one of {QUOTA_PERIODS}")
    for agent in agent_quotas:
        if not _AGENT_KEY.match(agent):
            raise ValueError(f"not a plain agent identity: {agent!r}")
    dims = {"Agent": '@((string)context.Variables["agent"])', "API": "@(context.Api.Id)",
            "Model": "@((string)context.Request.Body?.As<JObject>(preserveContent: true)?[\"model\"] ?? \"unknown\")"}
    dims.update(dimensions or {})
    if len(dims) > MAX_METRIC_DIMENSIONS:
        raise ValueError(f"llm-emit-token-metric accepts at most {MAX_METRIC_DIMENSIONS} dimensions")
    for name in (metric_namespace, backend_id, identity_claim, *dims):
        if not _NAME.match(name):
            raise ValueError(f"not a plain identifier: {name!r}")
    dim_xml = "\n".join(f"      <dimension name={quoteattr(k)} value={quoteattr(v)} />" for k, v in dims.items())
    counter = quoteattr('@((string)context.Variables["agent"])')
    whens = "\n".join(
        f"""      <when condition={quoteattr(f'@((string)context.Variables["agent"] == "{agent}")')}>
        <llm-token-limit counter-key={counter}
          tokens-per-minute="{tokens_per_minute}"
          token-quota="{int(quota)}" token-quota-period="{quota_period}"
          estimate-prompt-tokens="false"
          remaining-quota-tokens-header-name="x-quota-remaining-tokens" />
      </when>""" for agent, quota in agent_quotas.items())
    claim = quoteattr(f'@(((Jwt)context.Variables["agent-jwt"]).Claims.GetValueOrDefault("{identity_claim}", ""))')
    return f"""<policies>
  <inbound>
    <base />
    <validate-azure-ad-token tenant-id="{{{{entra-tenant-id}}}}" output-token-variable-name="agent-jwt">
      <audiences><audience>{{{{gateway-audience}}}}</audience></audiences>
    </validate-azure-ad-token>
    <set-variable name="agent" value={claim} />
    <choose>
{whens}
      <otherwise>
        <return-response>
          <set-status code="403" reason="Agent has no quota on this route" />
        </return-response>
      </otherwise>
    </choose>
    <set-backend-service backend-id={quoteattr(backend_id)} />
    <authentication-managed-identity resource="{COGNITIVE_SERVICES_AUDIENCE}" />
    <llm-emit-token-metric namespace={quoteattr(metric_namespace)}>
{dim_xml}
    </llm-emit-token-metric>
  </inbound>
  <backend><base /></backend>
  <outbound><base /></outbound>
  <on-error><base /></on-error>
</policies>"""


def policy_agent_quotas(policy_xml_root: Any) -> dict[str, int]:
    """Read back {agent: token-quota} from a parsed `messages_route_policy` document (a minidom Document)."""
    out = {}
    for when in policy_xml_root.getElementsByTagName("when"):
        agent = re.fullmatch(r'@\(\(string\)context\.Variables\["agent"\] == "([^"]+)"\)', when.getAttribute("condition"))
        limit = when.getElementsByTagName("llm-token-limit")
        if agent and limit:
            out[agent.group(1)] = int(limit[0].getAttribute("token-quota"))
    return out


# Shared by the generated MCP policy and its Python mirror: reason -> (HTTP status, JSON-RPC code, message).
MCP_DENIALS = {
    "malformed_json": (400, -32700, "request body is not valid JSON"),
    "malformed_jsonrpc": (400, -32600, "invalid JSON-RPC 2.0 request"),
    "missing_tool_name": (400, -32602, "tools/call needs a string params.name"),
    "tool_not_allowed": (403, -32001, "tool not allowed by gateway policy"),
}


def mcp_allowlist_policy(allowed_tools: list[str]) -> str:
    """Inbound policy XML for an MCP endpoint: `tools/call` only for allow-listed tool names.

    The `mcp-verdict` expression applies the same ordered checks as `mcp_decision`:
    a JSON-RPC 2.0 envelope with a string method first, then `tools/call` with a
    string tool name on the allow-list. Other well-formed requests (`tools/list`,
    `initialize`, notifications) pass. The body is read as a `JToken`, so text that
    is not JSON (or no body) fails the parse and is answered in `on-error` with a
    JSON-RPC parse error (-32700), while valid JSON that is not a request object
    (for example `[]`) is an invalid request (-32600), as JSON-RPC 2.0 section 5
    specifies. Every denial
    echoes the request's string or integer `id`, or null when there is none. The
    C# expressions are not executed by this workshop; `mcp_decision` and
    `mcp_denial` mirror them.
    """
    if not allowed_tools:
        raise ValueError("an empty allow-list would deny every tool; say which tools are allowed")
    for t in allowed_tools:
        if not _NAME.match(t):
            raise ValueError(f"not a plain tool name: {t!r}")
    names = ", ".join(f'"{t}"' for t in allowed_tools)
    verdict = f"""@{{
        var tok = context.Variables["rpc"] as JToken;
        if (tok == null || tok.Type == JTokenType.None) {{ return "malformed_json"; }}
        var rpc = tok as JObject;
        if (rpc == null) {{ return "malformed_jsonrpc"; }}
        var v = rpc["jsonrpc"];
        if (v == null || v.Type != JTokenType.String || (string)v != "2.0") {{ return "malformed_jsonrpc"; }}
        var m = rpc["method"];
        if (m == null || m.Type != JTokenType.String) {{ return "malformed_jsonrpc"; }}
        if ((string)m != "tools/call") {{ return "allow"; }}
        var p = rpc["params"] as JObject;
        var n = p == null ? null : p["name"];
        if (n == null || n.Type != JTokenType.String || ((string)n).Length == 0) {{ return "missing_tool_name"; }}
        var allowed = new [] {{ {names} }};
        return allowed.Contains((string)n) ? "allow" : "tool_not_allowed";
      }}"""
    verdict_var = '(string)context.Variables["mcp-verdict"]'
    codes = " : ".join(f'{verdict_var} == "{r}" ? {c}' for r, (_, c, _) in MCP_DENIALS.items()) + " : -32603"
    msgs = " : ".join(f'{verdict_var} == "{r}" ? "{m}"' for r, (_, _, m) in MCP_DENIALS.items()) + ' : "denied"'
    statuses = " : ".join(f'{verdict_var} == "{r}" ? {s}' for r, (s, _, _) in MCP_DENIALS.items()) + " : 403"
    deny_body = f"""@{{
            var rpc = context.Variables.ContainsKey("rpc") ? context.Variables["rpc"] as JObject : null;
            var id = rpc == null ? null : rpc["id"];
            JToken rid = (id != null && (id.Type == JTokenType.String || id.Type == JTokenType.Integer)) ? id : JValue.CreateNull();
            return new JObject(new JProperty("jsonrpc", "2.0"), new JProperty("id", rid),
              new JProperty("error", new JObject(new JProperty("code", {codes}),
                new JProperty("message", {msgs})))).ToString(Newtonsoft.Json.Formatting.None);
          }}"""
    _, parse_code, parse_msg = MCP_DENIALS["malformed_json"]
    return f"""<policies>
  <inbound>
    <base />
    <set-variable name="rpc" value={quoteattr("@(context.Request.Body.As<JToken>(preserveContent: true))")} />
    <set-variable name="mcp-verdict" value={quoteattr(verdict)} />
    <choose>
      <when condition={quoteattr(f'@({verdict_var} != "allow")')}>
        <return-response>
          <set-status code={quoteattr(f"@({statuses})")} reason="Refused by gateway MCP policy" />
          <set-header name="Content-Type" exists-action="override"><value>application/json</value></set-header>
          <set-body>{escape(deny_body)}</set-body>
        </return-response>
      </when>
    </choose>
  </inbound>
  <backend><base /></backend>
  <outbound><base /></outbound>
  <on-error>
    <base />
    <choose>
      <when condition={quoteattr('@(!context.Variables.ContainsKey("rpc"))')}>
        <return-response>
          <set-status code="400" reason="Not valid JSON" />
          <set-header name="Content-Type" exists-action="override"><value>application/json</value></set-header>
          <set-body>{{"jsonrpc":"2.0","id":null,"error":{{"code":{parse_code},"message":"{parse_msg}"}}}}</set-body>
        </return-response>
      </when>
    </choose>
  </on-error>
</policies>"""


def _read_body(body: Any) -> tuple[bool, Any]:
    """Mirror of `Body.As<JToken>`: (parsed, value).

    `str`/`bytes` are the raw request text and are parsed; `None` means no body (a parse
    failure, like an empty body); any other value is an already-parsed JSON value.
    """
    if body is None:
        return False, None
    if isinstance(body, (str, bytes, bytearray)):
        try:
            return True, json.loads(body)
        except ValueError:
            return False, None
    return True, body


def mcp_decision(body: Any, allowed_tools: list[str]) -> tuple[str, str]:
    """Local mirror of the policy's `mcp-verdict`: ('allow'|'deny', reason), same checks in the same order.

    `body` is the raw request text (`str`/`bytes`), `None` for no body, or an already-parsed JSON value.
    Text that is not JSON is `malformed_json` (-32700); valid JSON that is not a JSON-RPC 2.0
    request object, such as `[]`, is `malformed_jsonrpc` (-32600).
    """
    parsed, body = _read_body(body)
    if not parsed:
        return "deny", "malformed_json"
    if not isinstance(body, dict) or body.get("jsonrpc") != "2.0" or not isinstance(body.get("method"), str):
        return "deny", "malformed_jsonrpc"
    if body["method"] != "tools/call":
        return "allow", "not_a_tool_call"
    params = body.get("params")
    name = params.get("name") if isinstance(params, dict) else None
    if not isinstance(name, str) or not name:
        return "deny", "missing_tool_name"
    return ("allow", "allow_listed") if name in allowed_tools else ("deny", "tool_not_allowed")


def mcp_denial(body: Any, reason: str) -> tuple[int, dict[str, Any]]:
    """Local mirror of the policy's denial: (HTTP status, JSON-RPC error response echoing the request id)."""
    status, code, message = MCP_DENIALS[reason]
    body = _read_body(body)[1]
    rid = body.get("id") if isinstance(body, dict) else None
    if isinstance(rid, bool) or not isinstance(rid, (str, int)):
        rid = None
    return status, {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def metric_record(usage: Any, *, model: str, business_unit: str, api: str = "anthropic-messages") -> dict[str, Any]:
    """The token metric `llm-emit-token-metric` would record for one Messages response (local mirror)."""
    i, o = int(getattr(usage, "input_tokens", 0) or 0), int(getattr(usage, "output_tokens", 0) or 0)
    return {"namespace": "fsiws-claude", "dimensions": {"API": api, "Model": model, "BusinessUnit": business_unit},
            "prompt_tokens": i, "completion_tokens": o, "total_tokens": i + o}

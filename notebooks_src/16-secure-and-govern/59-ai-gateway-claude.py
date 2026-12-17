#%% md
# 59 - AI Gateway in front of Claude: token limits, metrics and MCP governance

**Duration** 45 minutes | **Tier** Extension (facilitator demo) | **Path** Secure and govern

[![capability: ai-gateway](https://img.shields.io/badge/ai--gateway-not%20live%20validated-lightgrey)](../docs/compatibility.md) **Accepted on 17 December 2026** for local gateway policy checks and a direct Claude call. No API Management (APIM) v2 instance or AI Gateway was provisioned for this workshop, because of its cost and provisioning time, so the policies have not been imported or exercised against a live gateway. The one live step calls Claude in Foundry directly and mirrors the metric the gateway would emit.

## What you will learn

1. Turn each agent's monthly USD budget into an `llm-token-limit` token quota, and see which agents a gateway would have throttled last month and which it could not stop because they bypass it.
2. Measure the Claude spend that Foundry's cost controls do not cover, and build a chargeback table by business unit.
3. Build the APIM inbound policy for an Anthropic Messages route: managed-identity authentication, a token limit and a token metric per business unit and model.
4. Build an MCP allow-list policy and check its decisions against a payment-operations tool list.
5. Send one Claude request and read the token metric the gateway would record for it.

## Example scenario and your role

You are the **platform owner for AI** at Meridian Financial Group (S20, governed model and MCP access). Finance wants a hard monthly ceiling for every agent and a chargeback per business unit; the payments team wants agents to reach only read-only MCP tools. Foundry's cost controls do not cover Claude, so the control point is the gateway in front of it.

## Architecture

```mermaid
flowchart LR
  A[Agents by business unit] -->|Messages API| G[AI Gateway / APIM v2]
  G -->|llm-token-limit, llm-emit-token-metric, managed identity| F[Claude in Microsoft Foundry]
  A -->|MCP tools/call| G2[Gateway MCP policy]
  G2 -->|allow-listed tools only| M[Payments MCP server]
  X[Agents that bypass the gateway] -.->|no limit, no metric| F
```

Text equivalent: agents send Claude requests through the gateway, which authenticates to Foundry with its managed identity, enforces a per-agent token quota and emits a token metric per business unit and model. MCP tool calls pass a second policy that allows only listed tools. Agents that call Foundry directly skip both controls. In this notebook the gateway is described and mirrored in Python; only the direct Claude call is live.

## Prerequisites and cost ceiling

- [Setup and preflight](../00-setup/README.md) passed, with the `small` role pointing at a Claude Haiku 5.5 deployment.
- No APIM or AI Gateway is needed. To import the policies into a real gateway, see the facilitator run sheet; an APIM v2 tier or AI Gateway is a billable resource and is not created by this notebook.
- **Cost ceiling: USD 0.01 per learner per run, enforced** by `BudgetGuard(max_usd=0.01)` before the one Claude request.

## Data classification

All data is synthetic and classified Public: the D08 agent estate (`data/synthetic/agent_estate_cost.jsonl`) and its answer key. Prices in D08 are illustrative list prices from the December 2026 research snapshot.

## Environment variables and authentication

| Variable | Purpose | Required |
|---|---|---|
| `ANTHROPIC_FOUNDRY_RESOURCE` or `ANTHROPIC_FOUNDRY_BASE_URL` (via `config/models.yaml`) | Locates your Claude deployment | Required for step 5 |

Authentication is Entra ID only (`DefaultAzureCredential`). The first code cell removes any API key variable from the kernel, and the gateway policy authenticates to Foundry with a managed identity, never a key.

## Minimum live path and safe stop point

Steps 1 to 4 run offline. Step 5 is the live path. **Safe stop point: after step 4** you have the quota outcomes, chargeback and both policies.

#%% code
import json, os, sys
from pathlib import Path
REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT: raise RuntimeError("Could not locate repo root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_FOUNDRY_API_KEY"):
    os.environ.pop(name, None)
from fsi_workshop import ai_gateway as gw
estate = gw.load_estate()
key = gw.load_answer_key()
print(f"{len(estate)} agents; {sum(r['gateway'] == 'ai_gateway' for r in estate)} behind the gateway")

#%% md
## Step 1: a token quota per agent, and what it would have done

APIM's `llm-token-limit` counts tokens, not dollars. The helper sets each agent's monthly quota to the token count at which its own price mix reaches its USD budget, and the gateway counts it against that agent's own identity (step 3). Once an agent uses its monthly quota, the gateway refuses its requests with HTTP 403 until the period resets; HTTP 429 is a different control, for bursts above the tokens-per-minute limit. An agent that calls Foundry directly gets neither.

Expected output: `throttled` AGT-006 and AGT-013; `unenforced_bypass` AGT-021 and AGT-022. The over-budget list matches the D08 answer key.

#%% code
outcomes = gw.token_limit_outcomes(estate)
for o in outcomes:
    if o["outcome"] != "within_quota":
        print(f"{o['outcome']:<18} {o['agent_id']}  spend ${o['cost_usd']:>7,.2f} / budget ${o['budget_usd']:>6,.2f}  "
              f"tokens {o['tokens']:>11,} / quota {o['quota_tokens']:>11,}  via {o['gateway']}")
assert sorted(o["agent_id"] for o in outcomes if o["over_budget"]) == sorted(key["over_budget"])

#%% md
## Step 2: the cost-control gap and chargeback

Foundry's cost controls (preview) do not cover Claude, so the gateway's token metric is where Claude spend becomes visible per business unit.

Expected output: USD 1,809.91 of Claude spend (94.8% of the total) outside Foundry cost control, and a chargeback table whose totals match the answer key.

#%% code
gap = gw.claude_spend_outside_cost_control(estate)
print(f"Claude spend not covered by Foundry cost control: ${gap['claude_spend_not_covered_usd']:,.2f} ({gap['share_of_total_pct']}% of total)")
print(f"{'business unit':<28} {'via gateway':>12} {'direct':>10} {'tokens':>14}")
for bu, v in gw.chargeback(estate).items():
    print(f"{bu:<28} ${v['gateway_usd']:>11,.2f} ${v['direct_usd']:>9,.2f} {v['tokens']:>14,}")
assert gap == key["cost_control_gap"]

#%% md
## Step 3: the Messages route policy

Build the inbound policy for the bank's Claude route. Each agent calls the gateway with its own Entra token (its Entra Agent ID, notebook 58). The gateway validates the token, reads the agent's client ID from the `azp` claim, which the agent cannot set itself, and applies that agent's own monthly quota from step 1, counted per agent. A caller with no quota on the route is refused. The gateway then authenticates to Foundry with its managed identity and emits a token metric with the agent, business unit and model as dimensions. The helper refuses a missing limit, an unknown quota period or more than five metric dimensions.

In this notebook the D08 agent IDs stand in for the agents' Entra client IDs; in a real gateway, key the quotas by each agent's client ID.

Expected output: well-formed policy XML with `validate-azure-ad-token`, one `llm-token-limit` per bank gateway agent with `token-quota-period="Monthly"`, `authentication-managed-identity` and `llm-emit-token-metric`. Reading the quotas back from the XML reproduces step 1: AGT-006 is over its own quota and the other bank agents are within theirs.

#%% code
bank = [o for o in outcomes if o["business_unit"] == "Meridian Bank N.A." and o["gateway"] == "ai_gateway"]
bank_quotas = {o["agent_id"]: o["quota_tokens"] for o in bank}
policy_xml = gw.messages_route_policy(agent_quotas=bank_quotas, tokens_per_minute=50_000,
                                      dimensions={"BusinessUnit": "meridian-bank"})
print(policy_xml)
import xml.dom.minidom
in_policy = gw.policy_agent_quotas(xml.dom.minidom.parseString(policy_xml))
assert in_policy == bank_quotas
for o in bank:
    state = "over its own quota" if o["tokens"] > in_policy[o["agent_id"]] else "within its own quota"
    print(f"{o['agent_id']}  used {o['tokens']:>11,} / quota {in_policy[o['agent_id']]:>11,}  {state}")

#%% md
## Step 4: govern MCP tool calls

The payments MCP server exposes read and write tools. The gateway allows only the read-only ones. The policy first checks the JSON-RPC envelope (version `2.0` and a string method), then refuses a `tools/call` without a tool name with HTTP 400 and a call to any tool outside the allow-list with HTTP 403, before it reaches the server. Text that is not JSON gets a JSON-RPC parse error (-32700); valid JSON that is not a request object, such as `[]`, is an invalid request (-32600). Every refusal is a JSON-RPC error that carries the request's `id`, so an MCP client can match it to its call. The Python mirror applies the same checks in the same order; the policy's C# expressions are not executed in this workshop.

Expected output: `tools/list`, `get_payment` and `list_exceptions` allowed; `release_payment` denied with HTTP 403 `tool_not_allowed` and `"id": 4`; the call without a tool name denied with HTTP 400; the wrong JSON-RPC version, the empty object and the raw body `[]` denied with HTTP 400 `malformed_jsonrpc` (-32600); the truncated raw body denied with HTTP 400 `malformed_json` (-32700).

#%% code
ALLOWED = ["get_payment", "list_exceptions"]
mcp_xml = gw.mcp_allowlist_policy(ALLOWED)
xml.dom.minidom.parseString(mcp_xml)
calls = [
    {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_payment", "arguments": {"payment_id": "PAY-0001"}}},
    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_exceptions", "arguments": {}}},
    {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "release_payment", "arguments": {"payment_id": "PAY-0001"}}},
    {"jsonrpc": "2.0", "id": 5, "method": "tools/call"},
    {"jsonrpc": "1.0", "id": 6, "method": "tools/call", "params": {"name": "get_payment"}},
    {},
]
for c in calls:
    decision, why = gw.mcp_decision(c, ALLOWED)
    line = f"{str(c.get('method', '-')):<11} {str((c.get('params') or {}).get('name', '-')):<16} {decision:<6} {why}"
    if decision == "deny":
        status, err = gw.mcp_denial(c, why)
        line += f"  -> HTTP {status} {json.dumps(err)}"
    print(line)
for raw in ("[]", '{"jsonrpc": "2.0", "method"'):  # raw request text, as the gateway reads it
    decision, why = gw.mcp_decision(raw, ALLOWED)
    status, err = gw.mcp_denial(raw, why)
    print(f"{raw!r:<30} {decision:<6} {why}  -> HTTP {status} {json.dumps(err)}")

#%% md
## Step 5: one Claude request and its token metric

Send one request to Claude directly (no gateway in this run) and build the metric record that `llm-emit-token-metric` would emit for it. Claude drafts the rollout note for the platform board from the facts above.

Expected output: a note of at most 120 words that names AGT-021 and AGT-022 as bypassing the gateway, then the metric record and the cost estimate.

#%% code
from fsi_workshop.budget import BudgetGuard, estimate_usd
from fsi_workshop.clients import workshop_client
from fsi_workshop.thinking import output_cap, thinking_off
client, model, cfg = workshop_client("small")
guard = BudgetGuard(max_usd=0.01, max_requests=1, label="59")
facts = {"throttled_at_gateway": [o["agent_id"] for o in outcomes if o["outcome"] == "throttled"],
         "over_budget_bypassing_gateway": [o["agent_id"] for o in outcomes if o["outcome"] == "unenforced_bypass"],
         "all_agents_bypassing_gateway": key["governance_gaps"]["bypasses_ai_gateway"],
         "claude_spend_outside_cost_control": gap}
prompt = ("You advise Meridian's platform board. Using only these facts, write at most 120 words recommending how to "
          "route the remaining agents through the AI Gateway. Say which decisions need a named human owner.\n"
          + json.dumps(facts))
# Thinking off where the model allows it (Haiku 5.5: disabled), and a cap with room for any thinking it can still
# emit. 120 words is about 160 tokens; 400 leaves room for a short preamble without truncating the answer.
cap = output_cap(model, 400)
guard.check_before_request(model, projected_input=len(prompt) // 3, projected_output=cap)
msg = client.messages.create(model=model.deployment, max_tokens=cap, messages=[{"role": "user", "content": prompt}], **thinking_off(model))
guard.record(model, msg.usage)
print("".join(b.text for b in msg.content if b.type == "text"))
print(json.dumps(gw.metric_record(msg.usage, model=model.deployment, business_unit="Meridian Financial Group"), indent=2))
print(f"estimated USD {estimate_usd(model, msg.usage.input_tokens, msg.usage.output_tokens):.5f}")
print(guard.summary())

#%% md
## Failure injection: remove the limit

Try to build the policy with `tokens_per_minute=0`, and an MCP allow-list with an injected tool name. Both must be refused before anything could reach a gateway.

Expected error: two `ValueError` messages.

#%% code
for build in (lambda: gw.messages_route_policy(agent_quotas=bank_quotas, tokens_per_minute=0),
              lambda: gw.mcp_allowlist_policy(['get_payment"); return true; //'])):
    try:
        build()
        print("Unexpected: accepted")
    except ValueError as exc:
        print("refused:", exc)

#%% md
## Why this works

The gateway is the only place where every Claude request passes one point that the business owns: identity (each agent's validated Entra token in, managed identity to Foundry, no keys in agents), quantity (a token quota per agent) and visibility (token metric per business unit and model). Change one design choice and see what breaks: an agent that calls Foundry directly keeps working and spends without limit, so the routing rule (every deployed agent behind the gateway) matters as much as the policy itself.

## Security and responsible-AI checkpoint

- The gateway authenticates to Foundry with a managed identity; agents hold no Foundry keys.
- Quotas and tool allow-lists fail closed: a missing limit, an agent without a quota, a malformed JSON-RPC request or a tool outside the allow-list is refused.
- MCP write tools (`release_payment`) are not reachable through the gateway; payment release stays a human checker action (notebooks 57 and 58).
- The board note is a draft; routing decisions belong to a named human owner.
- See [responsible AI guidance](../docs/governance/responsible-ai.md).

## Knowledge check

1. Why are AGT-021 and AGT-022 over budget but not throttled?
2. Why does the quota count tokens rather than dollars?
3. What does the MCP policy do with a `tools/list` request?

<details>
<summary>Answers</summary>

1. They call Foundry directly, so no gateway policy sees their traffic.
2. `llm-token-limit` counts tokens; the helper converts each agent's USD budget to tokens at its own price mix.
3. It passes it through: only `tools/call` for a tool outside the allow-list is refused.

</details>

## Stretch challenge (optional)

Pool the bank's quotas instead: one `llm-token-limit` keyed on the APIM subscription, with the sum of the agents' quotas. Work out from step 1 why AGT-006 would no longer be stopped. Then discuss why the counter key must come from a validated token claim rather than a header the agent sets.

## Cleanup

This notebook creates no Azure resources and writes no local files. If your facilitator imported the policies into a gateway, see [the cleanup inventory](../docs/delivery/cleanup.md).

## Accessibility notes

Every result is printed as text; nothing relies on colour. The architecture diagram has a full text equivalent above.

## References

- [GenAI gateway capabilities in Azure API Management](https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities)
- [llm-token-limit policy](https://learn.microsoft.com/azure/api-management/llm-token-limit-policy)
- [llm-emit-token-metric policy](https://learn.microsoft.com/azure/api-management/llm-emit-token-metric-policy)
- [APIM Unified Model API](https://learn.microsoft.com/azure/api-management/unified-model-api)
- [Claude in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models)

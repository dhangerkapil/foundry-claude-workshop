# 59 - AI Gateway in front of Claude: token limits, metrics and MCP governance

**Scenario:** S20, Meridian governed model and MCP access. **Time:** 45 minutes.
**Mode:** facilitator demo. Steps 1 to 4 and the failure injection are offline; step 5 is one live Claude call. No APIM v2 or AI Gateway was provisioned for this workshop (cost and provisioning time), so the gateway policies are built and checked locally but **not live validated**.
**Needs:** the `small` role on a Claude Haiku 5.5 deployment. Creates no Azure resources.
**ZT AI cross-references by ID only** (from the research mapping, section 8.6): model and platform governance AI_069, AI_105; monitoring and detection AI_089, AI_104; identity for agents AI_003. Token quota (RPM/ITPM/OTPM) and cost attribution are not covered by ZT and are authored here. **Last verified:** local policy checks 2026-12-15. **Live run pending (T24)** for the step 5 Claude call (see Evidence).

## Before (T-1 day)

- Run the notebook once; note the token counts in step 5.
- Optional, only if your organisation already runs an APIM v2 tier or AI Gateway with an Anthropic Messages backend: import the step 3 policy on a test API and the step 4 policy on a test MCP API, and record the responses: 403 once an agent's monthly quota is used, 429 for a burst above tokens per minute, 403 for a disallowed tool and 400 for a malformed JSON-RPC request. Replace the D08 agent IDs with the agents' Entra client IDs and set the `entra-tenant-id` and `gateway-audience` named values first. Do not provision a gateway for the workshop; it is billable.

## Talk track (2 minutes or less)

Say: "Foundry's cost controls don't cover Claude. The gateway is where a business owns identity, quantity and visibility for every Claude call."
Avoid: "The gateway stops all overspend." It only sees traffic routed through it; step 1 shows two agents it cannot stop.

## Run sheet

| # | Where / exact cell | Behind the scenes | Point at and say | Expected output | If it fails |
| --- | --- | --- | --- | --- | --- |
| 0 | Setup cell | Removes API key variables; loads D08 | Synthetic estate, 26 agents | `26 agents; 20 behind the gateway` | Regenerate data: `python -m fsi_workshop.cli generate-data` |
| 1 | Step 1 | Converts USD budgets to token quotas | Quotas count tokens; the gateway can only stop what it sees | `throttled` AGT-006, AGT-013; `unenforced_bypass` AGT-021, AGT-022 | Assertion error: D08 changed; regenerate |
| 2 | Step 2 | Sums Claude spend not covered by Foundry cost control | About 95% of spend is invisible to the preview cost controls | USD 1,809.91 (94.8%); chargeback for four business units | As step 1 |
| 3 | Step 3 | Builds policy XML; parses it; reads the quotas back | Each agent's quota is keyed to its validated Entra identity, not a shared bucket; managed identity to Foundry, no keys | One `llm-token-limit` per bank agent; AGT-006 over its own quota | `ValueError`: show the guard working, then fix the argument |
| 4 | Step 4 | Builds the MCP allow-list policy; mirrors its decisions | Write tools never reach the server | `release_payment deny tool_not_allowed -> HTTP 403` with `"id": 4`; missing name, bad version and raw `[]` denied with HTTP 400 (`-32600`/`-32602`), truncated JSON with `-32700` | As step 3 |
| 5 | Step 5 | One Messages request under a USD 0.01 `BudgetGuard` | This is the metric the gateway would emit | A short note; a metric record with token counts | 429: wait and re-run once. Otherwise show the retained output |
| 6 | Failure injection | Asks for a policy without a limit and an injected tool name | Unsafe policies are refused before they exist | Two `refused:` lines | If either is accepted, stop: the guard is broken |

## Room risks and fallback ladder

- Learners may ask to see a real gateway. Say plainly that this workshop did not provision one, and show the policy XML and the Learn pages.
- Policy expression syntax (C# in `@(...)`) is unfamiliar to many; read the XML, not the expressions.

## Questions for the room

- Which of your agents call a model without going through a gateway today?
- Who sets the monthly token budget per business line, and who approves an increase?

## Evidence

- Local: the helper's quota outcomes, cost-control gap and chargeback match the D08 answer key exactly; both policies parse as well-formed XML; unit tests in `tests/unit/test_ai_gateway.py` cover the fail-closed guards.
- Not validated: the policies have not been imported into an APIM v2 tier or AI Gateway. Attribute names follow the Learn pages for `llm-token-limit`, `llm-emit-token-metric` and `authentication-managed-identity`, but a live import may surface schema or expression differences.
- T9 probe 12 (2026-12-15) found no API Management instance in the validation subscription; none was created for this lab.
- Live run pending (T24): the step 5 Claude call on the workshop Foundry project (record date, model, tokens and cost here when it runs).

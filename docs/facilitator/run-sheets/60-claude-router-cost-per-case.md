---
lab: 60
notebook: 17-operate-and-cost/60-claude-router-cost-per-case.ipynb
mode: demo-then-hands-on
needs: [Claude Haiku 5.5 deployment, Entra inference RBAC, configured model prices]
capacity: {rpm_per_learner: 2, itpm_per_learner: 8192, cold_start: false}
tasks: [OPS-001]
zt: []
last_verified: 2026-12-17
by: codex
audience: facilitator
---

# Notebook 60: routing constraints and cost per case

**Accepted on 2026-12-17.** The direct call ran. This result does not establish router availability. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

The dated direct-call receipt below verifies the earlier source only.
The separate 2026-12-15 21:41 UTC router preflight found zero available quota at
four regional usage endpoints. No resources or model requests were created;
see the [dated evidence](../../probes/operate-and-cost.md).

## Before (T-15)

Run `python scripts/run_notebooks.py --match 60-claude-router-cost-per-case --timeout 300` once. Require direct Haiku usage with `end_turn` and nonblank text, explicit pre-send Auto rejection and recorded T9 result, expected temperature HTTP 400 and a local receipt. Positive routing is unvalidated in the reference environment.

The configured `small`, `sonnet` and `opus` roles supply prices. Only `small` is called directly. The shared guard allows USD 0.10 and four attempted requests. On Haiku, budget up to 512 output tokens for the interpretation and 128 for the probe. The helper accounts for thinking, clamps each cap to the configured OTPM and reserves the amount sent. Failed requests keep their reservation. The notebook rejects Auto locally because it lacks a complete verified pool. Confirm the pool and current prices before using Auto in another environment.

Do not create deployments or supply provider attestation in this lab. The existing reference probe found no eligible in-pool version-1 Global Standard Claude deployment. Auto needs no named router; the named router's separate quota constraint does not change that fact.

## Talk track (under two minutes)

Say: "A cost report describes usage; a control determines whether a request is admitted. Claude's Foundry cost-control gap matters even when GPT has a budget. We will measure a small direct request, and show exactly why the router cannot run here."

Avoid saying: "Foundry budgets cap every model" or "a successful HTTP request resolves a case".

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | VS Code notebook kernel picker | Setup code before Step 1 | Entra refreshing provider; SDK retries disabled | USD 0.10 guard | Every attempt reserves cost | `SDK retries: 0` | Check preflight and credential profile |
| 1 | Step 1 | `estate = load_estate()` | Reads synthetic D08 locally | Case denominator | Token cost is one component | Five cost rows, no owner contacts | Regenerate shared data; do not substitute customer data |
| 2 | Step 2 | `coverage = sorted(...)` | Compares synthetic coverage flags | Claude false / GPT true | This is scenario evidence, not enforcement | Both providers represented | Recheck fixture version |
| 3 | Step 3 | `direct = bounded_message(...)` | One bounded real Haiku call | Real tokens versus reservation | Stop here once the answer is complete | Selected model, tokens, USD estimate, `end_turn` and visible text | Stop on `INCOMPLETE` or 429. Keep the guard and inspect the stop reason and usage |
| 4 | Step 4 | `route_prices = ...` | Local `model="auto"` pre-send guard | No new Auto transmission; recorded T9 HTTP 400 | The failure is a constraint, not a routed answer | Guard rejects; recorded insufficient instant-inference quota | Unexpected error fails visibly; use recorded T9 evidence |
| 5 | Step 5 | `try: bounded_message(...temperature=0)` | One real unsupported-parameter probe | HTTP 400, no retry | Configuration failure is terminal | Temperature rejection | If accepted, stop and refresh compatibility |
| 6 | Step 6 | `out_dir = ...` | Writes local receipt | Two attempts and reserved USD | Actual invoice and controls need separate evidence | `.artifacts/60-cost-per-case/receipt.json` | Check local permissions; never publish raw environment output |

## Room risks and fallback ladder

Rerun only after diagnosing the failure, preserving the shared guard. Then use recorded output, switch to demo-only, or skip the unavailable live slice and name what is missing. Do not induce load, bypass the attempt cap or substitute an unapproved region. Synthetic D08 plus the recorded router error remains a coherent offline explanation, labelled as such.

## Questions for the room and evidence

Ask which control actually limits Claude, why failed attempts consume a reservation, and what belongs in a resolved-case denominator. The 2026-12-15 live run returned a complete Claude Haiku 5.5 answer with 152 input and 125 output tokens, estimated at USD 0.0000777; the temperature probe returned HTTP 400 with no usage. See [operate-and-cost probe evidence](../../probes/operate-and-cost.md). Router failures and setup constraints are recorded in the [T9 probe](../../probes/2026-12-15-api-versions-router.md). Known limitation: no successful router, GPT-budget enforcement or gateway enforcement claim.

## Cleanup

Only `.artifacts/60-cost-per-case/receipt.json` and the executed notebook are created. Keep them as local evidence; see the [inventory](../../delivery/cleanup.md). No Azure resources are provisioned.

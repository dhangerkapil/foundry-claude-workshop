---
lab: 61
notebook: 17-operate-and-cost/61-quota-resilience-fallback.ipynb
mode: live-all
needs: ["deployment: distinct Sonnet and Haiku 5.5 Global Standard roles", "RBAC: inference on the Foundry account"]
capacity: {rpm_per_learner: 2, itpm_per_learner: 8192, cold_start: false}
tasks: [OPS-005, OPS-006, OPS-007]
zt: []
last_verified: 2026-12-17
by: codex
audience: facilitator
---

# 61 - Quota, resilience and fallback

**Accepted on 2026-12-17.** The direct call ran. Failure injection remains simulated. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

**Scenario:** S08, Meridian contact-centre operations. **Time:** 45 minutes.
The earlier source ran on 2026-12-15 with a visible Claude Haiku 5.5 answer and the expected temperature HTTP 400, but did not retain its stop reason. No injected status is presented as an observed Azure incident.

## Before (T-1 day)

- Complete preflight. In gitignored `config/models.yaml`, verify `sonnet` and `small` are distinct approved Global Standard Claude 5.5 deployments, with explicit model versions, RPM, ITPM (`tpm`), OTPM and positive prices. Prefer Haiku 5.5 for `small`. The live slice refuses Data Zone roles because the shared model schema does not name the zone.
- Run `python scripts/run_notebooks.py --match 61-quota-resilience-fallback --timeout 180`. Pass condition: one notebook succeeds; step 4 has real token usage and an explicit stop reason, step 5 records the expected temperature HTTP 400, and step 6 writes the local receipt. Record date/model/token counts/USD and stop reason before marking this sheet verified. Only `end_turn` supports the `complete` label; retain `truncated` when the stop reason is `max_tokens`.
- Check the two live attempts fit the shared **USD 0.10 / four-attempt** guard. Each attempt reserves 4,096 input and 128 output tokens; the capacity header conservatively totals two attempts, not measured traffic. The normal run makes one successful request plus one invalid-parameter probe; injected 429s cause no HTTP traffic. There is no load test, gateway deployment or quota change.
- Ensure `.artifacts/61-resilience/` is writable. Keep raw receipts and executed notebooks private; publish only sanitized summary evidence.

## Talk track (2 minutes or less)

Say: "Capacity has three separate meters. A retry spends time and may spend money. A fallback also has to preserve the bank's data boundary. We test those decisions locally, then make one real request to the selected Claude model."

Avoid: "We caused the service to throttle" or "The router guarantees residency." The 429s are injected, and the zone examples use fictional metadata.

## Run sheet

| # | Where to click | Exact cell / command | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Open notebook 61 and choose the workshop kernel | Setup cell after Minimum live path | Imports shared config and creates one guard | USD 0.10 and four attempts | Keep this guard across the entire run | Ready line; no request yet | Fix preflight/configuration before any live step |
| 1 | Step 1 | First code cell under Step 1 | Reads D08 AGT-008; plans 20 calls/minute | 76,000 ITPM and 8,540 OTPM | Monthly history is a planning assumption, not live capacity | 53,020 calls; 3,800 input and 427 output tokens per call; configured utilisation | Missing limits remain unknown; do not invent spare capacity |
| 2 | Step 2 | Code cell starting `policy = RetryPolicy` | Injects two 429s and computes decisions; no sleep/HTTP | `injected: true`, 2-second delay, `attempt_limit` | Server wait is a minimum; our allowance is a ceiling | Attempt 1 retry; attempt 2 stop; long server hint stopped | Use focused unit tests to diagnose; do not generate a real 429 |
| 3 | Step 3 | Code cell starting `zone_primary = Deployment` | Tests fictional US-zone policy; then selects configured Global fallback | `US-zone with only global router: stopped` | Availability cannot override boundary policy | Fictional same-zone allow and live small-role selection | If config is Data Zone, stop live path; offline test is still useful |
| 4 | Step 4 | Code cell starting `client = build_client` | One real Entra-authenticated Messages request, SDK retries zero, timeout 45 seconds | Real usage, `stop_reason`, `answer_status`; `primary_429_injected: true` | Injected primary failure, real selected backend | Claude 5.5 model ID, input/output tokens, estimated USD and explicit complete/truncated status; numbers vary | Real 429/timeout stops. Retain a capped answer as truncated; do not repeatedly reset the guard |
| 5 | Step 5 | Both negative tests in the Step 5 cell | Local zero-budget rejection, then one real `temperature=0` request | Local budget failure versus live HTTP 400 | A malformed request gets neither retry nor alternate backend | `BudgetExceeded before sending`; unsupported temperature HTTP 400 | If parameter is accepted, stop and recheck compatibility; do not pretend 400 occurred |
| 6 | Step 6 | Receipt-writing cell | Stores timestamp, policy trace, live usage and shared guard state | `.artifacts/61-resilience/receipt.json` | Keep observed and injected evidence distinguishable | Receipt path and guard summary | Keep in-memory values; restore artifact-directory access |

## Room risks and fallback ladder

1. Rerun a local planning/policy cell when correcting input; it makes no network calls.
2. If the live service is unavailable, show a retained receipt with its real date and model, explicitly as recorded evidence.
3. Continue demo-only on the offline policy cells. Say that no live fallback was verified in this session.
4. Skip the live slice if no approved same-boundary deployment exists. Do not relax the allowlist or use global routing for a zone-bound workload.

The safe stop point after step 4 has the minimum live outcome. Steps 1-3 alone are an offline rehearsal, not the minimum live result. Do not restart the kernel to evade the budget. A real timed-out generation may still be billed; do not replay side effects.

## Questions for the room

- Where will your deployed service keep the shared attempt and budget state?
- Who approves a fallback's model and data boundary?
- Which meter binds first if the output length doubles?
- What should operations do when the only available candidate violates the required zone?

## Evidence and limitations

- D08 source: Public synthetic AGT-008, November 2026 history; 53,020 calls and 3,800/427 input/output tokens per call. Prices are illustrative source data, not current billing evidence.
- Live validation on **2026-12-15**: Claude Haiku 5.5, 122 input and 128 output tokens, estimated USD 0.0000762. The rejected temperature probe returned no usage. Two attempts reserved USD 0.0009472; this conservative reservation is separate from token usage and billing. Raw output remains in `.artifacts/`.
- Known distinctions: model-router Claude traffic requires version-1 Global Standard; this lab's live fallback is a direct configured deployment. Foundry cost-control coverage does not include Claude. The zero-dollar failure is local; the expected temperature HTTP 400 is live.
- No Azure resources are created. The [cleanup inventory](../../delivery/cleanup.md) lists the local receipt and runner output. The notebook contains no deletion code.

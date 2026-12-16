---
lab: 13
notebook: 03-structured-outputs/13-batch-extraction.ipynb
mode: demo-then-hands-on
duration_min: 35
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic KYC dataset and kyc_customer_risk schema, configured model prices for the budget guard]
capacity: {rpm_per_learner: 24, itpm_per_learner: 52800, cold_start: false}
tasks: [CLD-005]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 13: Batch KYC extraction with a budget guard

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 35 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 13-batch-extraction --timeout 300` once. Pass condition: setup prints the deployment and `records: 24`; the loop prints one `NN KYC-... stop_reason=... schema=PASS or FAIL cost_so_far=$...` line per processed record, or stops early with `stopping before record N: BudgetExceeded: ...` and the line about raising the cap deliberately; the summary cell prints `schema-pass rate: X/Y = ...` (or the no-records line), `per-record cost: $...`, the guard summary, and either the first failure with its errors or `no schema failures observed in this run`. Note where the USD 0.074 guard stopped, so you can tell the room.

The capacity figures are the worst case: up to 24 sequential calls, each projected by the guard at 2200 input and 500 output tokens. They are sequential, so the real per-minute rate depends on latency, but a full room running at once will exceed a shared deployment's ITPM. Run it as a demo first, then let learners run with the guard as shipped.

## Talk track (under two minutes)

Say: "A single good extraction proves nothing about a backlog. Here we loop the validated extractor over the dataset under a visible budget guard and measure schema-pass rate and cost per record. The guard is part of the design: it can stop the loop, and that is a result. Message Batches is not available for Claude on Microsoft Foundry, so a bounded synchronous loop is the pattern."

Avoid saying: "a high pass rate means the extractor is ready for a real deployment" or "we use the Batch API here".

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Section 1. Setup | `import os` | Removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small`, loads 24 records, creates `BudgetGuard(max_usd=0.074, max_requests=len(rows))` | `guard = BudgetGuard(` | Cost control is designed in, not bolted on | Deployment line and `records: 24` | Re-run preflight; regenerate data if missing; check model prices are configured |
| 1 | Section 1, second code cell | `records = []` | Per record: guard pre-check, one forced `record_kyc_risk` call (`max_tokens=700`), usage recorded, local schema validation | `guard.check_before_request(` and `cost_so_far` | Every request is admitted by the guard before it is sent | One line per record with `stop_reason`, `schema=PASS` or `FAIL` and running cost; possibly `stopping before record N: BudgetExceeded: ...` | 429: stop the room, wait, re-run once from the facilitator screen. An early budget stop is expected behaviour, not a failure |
| 2 | Section 1, third code cell | `passed = [r for r in records if not r["errors"]]` | Local pass-rate and per-record cost from the guard's recorded usage | Pass rate and per-record cost | Necessary, not sufficient | `schema-pass rate: X/Y = ...`, `per-record cost: $...`, guard summary, first failure or `no schema failures observed in this run` | If no records ran, the cap stopped the first request; say so and show the facilitator run |

## Room risks and fallback ladder

- 429 and ITPM exhaustion when many learners loop at once; this is the main risk. Stagger learners or keep it demo-only for large rooms.
- The budget guard may stop before all 24 records; do not raise it in the room without a reason.
- Entra token expiry during a long loop: re-run setup and the loop.

Ladder: re-run after diagnosing (never by raising the cap to hide a 429); recorded output pending T24, so use the facilitator's own T-15 run; then demo-only; then skip the live loop and tell the room pass rate and cost were not measured today.

## Questions for the room and evidence

- What else must a PoC have beyond schema-pass rate (analyst-labelled evaluation, injection tests, drift monitoring, queue-owner sign-off, human review for high-risk cases)?
- How would you spread a large backlog across your RPM, ITPM and OTPM quota without Message Batches?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md) and the [compatibility matrix](../../../config/compatibility.yaml).

## Cleanup

No files or Azure resources are created.

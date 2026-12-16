---
lab: 12
notebook: 03-structured-outputs/12-enums-and-validation.ipynb
mode: live-all
duration_min: 30
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic KYC dataset and kyc_customer_risk schema]
capacity: {rpm_per_learner: 2, itpm_per_learner: 4096, cold_start: false}
tasks: [CLD-005]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 12: Enums, required fields and one validation retry

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 30 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 12-enums-and-validation --timeout 300` once. Pass condition: setup prints the deployment line; the extraction cell prints `attempt 1: stop_reason=... latency_ms=... errors=N` and the record, plus an `attempt 2` block only if attempt 1 had validator errors; the comparison cell prints `analyst label versus schema-valid extraction`, four `expected=... model=...` lines (`entity_type`, `risk_rating`, `enhanced_due_diligence_required`, `flags`) and the closing sentence about shape versus correctness.

## Talk track (under two minutes)

Say: "Enums and required fields fail closed. When the validator finds errors, we feed them back exactly once and stop; an unbounded retry turns a bad prompt into a cost loop. Then we put the schema-valid answer next to the analyst label, because valid shape does not mean the right risk decision."

Avoid saying: "the retry fixes the answer" or "schema-valid means approved".

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Section 1. Setup | `import json` | Removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small`, picks KYC record index 5 | `os.environ.pop("ANTHROPIC_API_KEY", None)` | Entra ID only; there are no keys | `role 'small' resolves to deployment : ...` | Re-run preflight; regenerate data if the dataset is missing |
| 1 | Section 1, second code cell | `attempts = []` | `forced_kyc_extract` (forced `record_kyc_risk` tool, `max_tokens=700`), local validation, and one retry with the validator errors appended only if errors were found | `if errors:` | One retry, bounded; it costs tokens and latency | One or two `attempt N:` lines with `errors=` counts, each error, and the record JSON (truncated at 1200 characters) | 429: wait and re-run once. Errors remaining after attempt 2 are a result to discuss, not a crash |
| 2 | Section 1, third code cell | `final = attempts[-1][1]` | Local comparison of four fields with the analyst label in the dataset | Any `expected` and `model` mismatch | A mismatch here is a business-judgement error the schema cannot catch | Header line, four `expected=... model=...` lines, and `Schema-valid means the shape is acceptable. It does not prove the risk decision is correct.` | None needed: local only |

## Room risks and fallback ladder

- 429 when the room runs step 1 together (up to two calls per learner).
- Entra token expiry on idle kernels: re-run setup.
- Most runs may show no retry at all; that is fine, point at the `if errors:` branch and explain it.

Ladder: re-run after diagnosing; recorded output pending T24, so use the facilitator's own T-15 run; then demo-only; then skip the live slice and tell the room the retry and label comparison were explained, not shown.

## Questions for the room and evidence

- How many retries would your risk owners accept, and who pays for them?
- Which field mismatches should route a case to a human even when validation passes?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md) and the [compatibility matrix](../../../config/compatibility.yaml).

## Cleanup

No files or Azure resources are created.

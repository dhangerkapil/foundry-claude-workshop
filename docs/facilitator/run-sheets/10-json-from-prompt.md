---
lab: 10
notebook: 03-structured-outputs/10-json-from-prompt.ipynb
mode: live-all
duration_min: 20
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, synthetic KYC dataset (data/synthetic/kyc_onboarding.jsonl)]
capacity: {rpm_per_learner: 2, itpm_per_learner: 1024, cold_start: false}
tasks: [CLD-005]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 10: JSON from a prompt contract

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 20 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 10-json-from-prompt --timeout 300` once. Pass condition: the setup cell prints `role 'small' resolves to deployment : ...` and `loaded 24 synthetic KYC files`; section 2 prints two `attempt N: stop_reason=... latency_ms=...` blocks, each followed by up to 700 characters of reply and either `parsed route=... risk_rating=...` or `parse failed: ...`; section 3 prints `routes observed in this run: [...]`, one `OBSERVED:` line and the analyst label. A `RuntimeError` about truncation means the reply hit `max_tokens` (1800) and the run is not valid.

## Talk track (under two minutes)

Say: "We start with the weakest contract on purpose: ask for JSON and parse what comes back. Parsing proves the text is JSON, not that the queue label, the fields or the enum values match what the downstream queue expects. Route-label drift is an output-contract problem, not a parsing problem."

Avoid saying: "Claude always returns valid JSON if you ask nicely" or "this run did not drift, so the prompt is safe".

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Section 1. Setup | `import json` | Finds the repo root, removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small`, loads the KYC dataset, picks record index 1 | `os.environ.pop("ANTHROPIC_API_KEY", None)` | Entra ID only; there are no keys | `role 'small' resolves to deployment : ...` and `loaded 24 synthetic KYC files` | Re-run preflight; if the dataset is missing run `python -m fsi_workshop.cli generate-data` |
| 1 | Section 2. Prompt-only contract | `SYSTEM = """You extract KYC onboarding risk records for a bank.` | Two identical Messages API calls (`max_tokens=1800`), no tools, no schema, no validator | `route should be one short queue label.` | Nothing in the call path enforces the field list or the labels | Two attempts, each with `stop_reason`, latency, reply text, then `parsed route=...` or `parse failed: ...` | 429: wait and re-run once. `RuntimeError` on truncation: the reply hit `max_tokens`; diagnose before judging the contract |
| 2 | Section 3. What failed, even if parsing succeeded | `routes = [r.get("route") for r in results]` | Local comparison of the parsed `route` values plus the analyst label from the dataset | The two `OBSERVED:` branches | Either outcome teaches the same lesson: nothing prevents drift | `routes observed in this run: [...]`, then `OBSERVED: route drift occurred in this run.` or `OBSERVED: this run did not reproduce route drift...`, then the analyst label fields | If both parses failed the list is empty; say so and move on to notebook 11 |

## Room risks and fallback ladder

- 429 on the shared deployment if the whole room runs section 2 at once (two calls per learner).
- Entra token expiry on long-idle kernels: re-run the setup cell.
- Parsing may fail outright: that is a valid teaching result, not a lab failure.

Ladder: re-run after diagnosing the error; then recorded output (recorded output pending T24; use the facilitator's own T-15 run); then demo-only from the facilitator screen; then skip the live slice and tell the room the drift point was explained, not shown.

## Questions for the room and evidence

- Which of your downstream queues would silently accept `billing_disputes` when it expects `billing_disputes_queue`?
- What proves an extracted field is correct, as opposed to merely present?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md) and the [compatibility matrix](../../../config/compatibility.yaml).

## Cleanup

No files or Azure resources are created.

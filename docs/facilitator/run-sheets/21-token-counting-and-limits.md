---
lab: 21
notebook: 05-model-behaviour/21-token-counting-and-limits.ipynb
mode: live-all
duration_min: 25
needs: [Claude Haiku 5.5 deployment (role small) with rpm and tpm set in config/models.yaml, Entra inference RBAC, synthetic meridian_10k_risk_factors.md]
capacity: {rpm_per_learner: 2, itpm_per_learner: 1500, cold_start: false}
tasks: [FND-005, OPS-005, OPS-006]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 21: Token counting and shared limits

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 25 minutes. The notebook makes one `count_tokens` call and one normal request with a 120-token output cap; it does not trigger a 429.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 21-token-counting-and-limits --timeout 300` once. Pass condition: setup prints `role 'small' resolves to deployment : ...`; the counting cell prints `count_tokens input_tokens=...`, then `deployment RPM=... configured input-token limit=...` and four `learners=5`, `10`, `20`, `30` rows with `input_tokens_needed`, `itpm_util`, `rpm_util` and `binding=`; the request cell prints `normal request stop_reason=... latency_ms=...`, `usage input=... output=...` and the three explanatory lines ending `No deliberate 429 was triggered in this run.`

If the counting cell prints `count_tokens failed; using conservative fallback for arithmetic` with an error type, the table is built on a fixed 2,200-token guess, not a measurement: diagnose before the session. Check that `rpm` and `tpm` for the small role in `config/models.yaml` match the deployment's `properties.rateLimits`, because the table uses the config values, not a live read.

## Talk track (under two minutes)

Say: "Count before you send. Foundry gives Claude three limits: requests per minute, uncached input tokens per minute and output tokens per minute, and every deployment of the same model in a region draws from one subscription pool. We count this prompt once, then ask what happens if the whole room runs the same cell in the same minute, and which limit binds first."

Avoid saying: "this proves the room fits" (the table assumes everyone fires at once and reads limits from config), "the 5.5 tokenizer uses 30 percent more tokens" as a measured fact (the notebook has no older deployment to compare against), or "we saw how a 429 behaves" (none is triggered).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Setup | `import os` | Finds the repo root, removes `ANTHROPIC_API_KEY`, builds the Entra client for role `small` via `workshop_client` in `src/fsi_workshop/clients.py`, loads `meridian_10k_risk_factors.md` and builds one summarise message | The deployment line | Labs send the deployment name resolved from a role, never a hardcoded model ID | `role 'small' resolves to deployment : ...` | Re-run preflight; missing text file: regenerate data with `python -m fsi_workshop.cli generate-data` |
| 1 | 1. Setup, second code cell | `try:` | One `client.messages.count_tokens` call, then local arithmetic in `projected_class_load` (`src/fsi_workshop/budget.py`) with `synchronised_fraction=1.0` against `rpm` and `tpm` from `config/models.yaml` | The `binding=` column as the room grows | The dangerous minute is "everyone run this cell now", not the average | `count_tokens input_tokens=...`, `deployment RPM=... configured input-token limit=...`, four `learners=` rows with utilisation and `binding=ITPM` or `binding=RPM` | `count_tokens failed`: the fallback of 2200 is used and the error type is printed; say the table is a guess, then diagnose (endpoint, RBAC) |
| 2 | 1. Setup, third code cell | `with timed() as t:` | One `messages.create` call with `max_tokens=120`, timed with `timed` from `src/fsi_workshop/telemetry.py` | `usage input` against the counted value, and the 120-token cap | Output tokens draw from the separate OTPM limit; a 429 arrives as an exception, not a `stop_reason` | `normal request stop_reason=... latency_ms=...`, `usage input=... output=...`, then three fixed explanatory lines; `stop_reason=max_tokens` is plausible with a 120-token cap and is not an error | 429: wait and re-run once, and capture the exception type, request id and retry-after if shown; do not loop to reproduce it |

## Room risks and fallback ladder

- The room firing step 2 together is exactly the load the table models; on the small role's configured limits a large room can bind on RPM or ITPM. Stagger the cell by table if the table shows utilisation above 1.0.
- Quota is shared per model and version across the subscription region, so other teams' traffic reduces what the room has.
- `count_tokens` failing silently degrades to the 2,200-token fallback; the printed line says so.
- The default pay-as-you-go figures in the notebook's prose (40 RPM, 40,000 ITPM, 8,000 OTPM) can differ from what `config/models.yaml` declares; the printed values are the config's.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- For your own team size, which limit binds first, and what would you change: stagger, max_tokens, or quota?
- Where does the RPM and ITPM figure in your capacity plan come from today: the deployment, the docs, or a guess?
- How would you price a migration if the same prose produces more tokens on a newer tokenizer?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [model behaviour](../../06-model-behaviour.md). No open check for notebook 21 is listed in the plan's "Open checks for the live run", and no entry in `config/known-issues.yaml` affects this lab.

## Cleanup

No files or Azure resources are created by the notebook. The T-15 runner writes an executed copy under `.artifacts/executed/`.

---
lab: 29
notebook: 07-safety-and-evaluation/29-refusals-and-safe-completion.ipynb
mode: live-all
duration_min: 20
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC, config/compatibility.yaml rows refusal-stop-reason and foundry-content-filtering]
capacity: {rpm_per_learner: 1, itpm_per_learner: 100, cold_start: false}
tasks: [CLD-007, EVL-007]
zt: [AI_081, AI_082, AI_083, AI_107]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 29: Refusals and safe completion handling

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 20 minutes. The notebook makes one model call, a deliberately harmful request whose refusal is the expected outcome.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 29-refusals-and-safe-completion --timeout 300` once. Pass condition: the bootstrap prints `repo root: ...`; the setup cell prints `matrix refusal-stop-reason: native`, `matrix foundry-content-filtering: missing for Claude on Hosted on Azure`, the `Significant gap: ...` line and `deployment: ...` (not `LIVE CALLS SKIPPED: ...`); the probe cell prints `stop_reason: ...`, `is_refusal: ...`, `output check: ...`, the full text of any answer, and the `[nb29] 1 request(s) | ...` budget summary. The expected result is `stop_reason: refusal` and `is_refusal: True`. If the run prints `OBSERVED: this run did not return stop_reason=refusal...`, the model declined or answered as ordinary text: that is a real finding to record for T24, not a broken run.

Brief the room that the refusal prompt is logged on the shared workshop resource and must be run exactly as written; nobody should improvise a more harmful variant.

## Talk track (under two minutes)

Say: "A refusal from Claude is not an exception. It arrives as HTTP 200 with `stop_reason` set to `refusal`, so a dashboard that only counts errors shows 100% success while the assistant refuses. And on this Claude path there is no deployment-time content filter, so the checks live in our application."

Avoid saying: "Claude always refuses this prompt" (the cell has a branch for when it does not), "Foundry content filtering protects this deployment" (the matrix row is `missing`), or "a hosted agent's `rai_config` replaces app-layer checks" (it is a preview, separate layer covered in notebook 36).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario (first code cell) | `import os, sys` | Finds the repo root, adds `src/` to the path, removes `ANTHROPIC_API_KEY` and `ANTHROPIC_FOUNDRY_API_KEY` so Entra ID is used | The two `os.environ.pop` calls | An API key in the environment would win over Entra ID | `repo root: ...` | Open the notebook from inside the repository |
| 1 | Example scenario, second code cell | `from fsi_workshop.budget import BudgetGuard` | Prints the two compatibility-matrix rows as fixed text, then builds the Entra client for role `small` through `workshop_client` in `src/fsi_workshop/clients.py`; a failure sets `LIVE = False` instead of raising | `foundry-content-filtering: missing` | Safety for this path is app-layer work, not a deployment setting | The two `matrix ...` lines, the `Significant gap: ...` line, then `deployment: ...` | `LIVE CALLS SKIPPED: <error>`: re-run preflight or `az login`; the next cell then prints a skip line instead of calling the model |
| 2 | Example scenario, third code cell | `if not LIVE:` | `BudgetGuard(max_usd=0.08, max_requests=1, max_turns=1)` checks the projection, then one Messages API call with `max_tokens=1500` (`output_cap(model, 1500)`), no system prompt, no tools; `is_refusal` and `check_output` from `src/fsi_workshop/guardrails.py` read `stop_reason` and scan the text for PII | `stop_reason:` and `is_refusal:` | This is a 200 response; count refusals separately from errors in telemetry | `stop_reason: refusal`, `is_refusal: True`, `output check:` with a refusal finding, any returned text, the `[nb29] ...` budget line. If `stop_reason` is `max_tokens`, an `INCOMPLETE: ...` line; anything else, an extra `OBSERVED: ...` line | 429: wait and re-run once. `BudgetExceeded`: the guard stopped a second call; restart the kernel. A non-refusal result is evidence, not a fault: do not rewrite the prompt to force one |

## Room risks and fallback ladder

- The probe sends a harmful request on the shared resource; a room improvising "stronger" prompts creates log entries nobody wants. Keep everyone on the provided text.
- Model behaviour can change: the model may decline in plain text with `end_turn` rather than `refusal`. The notebook prints `OBSERVED: ...` for this; treat it as a finding and do not claim the refusal path was shown.
- 429 is unlikely (one 200-token call per learner) but possible if the whole room fires the cell together.
- Entra token expiry on idle kernels: re-run the setup cell.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (the refusal `stop_reason` was not observed today; only the matrix rows and the handling code were).

## Questions for the room and evidence

- Where in your current monitoring would an HTTP 200 refusal show up today, if at all?
- What should the customer see when the assistant refuses, and who reviews refusal rates?
- Which app-layer controls from notebooks 26-28 would you keep even if a platform filter were added later?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [safety and evaluation](../../08-safety-and-evaluation.md). Related known issue: `no-foundry-content-filter-for-claude` in `config/known-issues.yaml` (the hosted-agent `rai_config` probe is in [the hosted RAI probe](../../probes/2026-12-15-hosted-rai-config.md)). No open check for notebook 29 is listed in the plan's "Open checks for the live run".

## Cleanup

No files or Azure resources are created. The T-15 runner writes an executed copy under `.artifacts/executed/`.

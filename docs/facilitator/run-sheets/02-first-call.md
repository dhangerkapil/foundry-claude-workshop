---
lab: 2
notebook: 01-messages-api/02-first-call.ipynb
mode: live-all
duration_min: 10
needs: [Claude Haiku 5.5 deployment (role small), Entra inference RBAC on the Foundry resource, az login session with ANTHROPIC_API_KEY unset, synthetic complaints dataset (data/synthetic/complaints.jsonl)]
capacity: {rpm_per_learner: 1, itpm_per_learner: 512, cold_start: false}
tasks: [CLD-001, FND-002]
zt: [AI_077]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 02: your first Entra-authenticated Claude call on Microsoft Foundry

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload: kernel start-up and Azure CLI token calls timed out), and the offline build `--check` and `--lint` pass. Duration 10 minutes. The notebook makes one Messages API call; every other cell reads the response or runs locally.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 02-first-call --timeout 300` once. Pass condition: setup prints `repo root: ...` (and `Removed ANTHROPIC_API_KEY ...` only if one was set); the client cell prints `role 'small' resolves to deployment : ...`, `hosting version`, and the input and output cost per Mtok; the data cell prints `loaded N synthetic complaints` and the wrapped `<complaint>` block; the call cell prints `completed in ... ms`; the response cell prints `id`, `model`, `role`, `stop_reason` (should read `end_turn`), `stop_seq` and `usage input=... output=...`; the content cell prints one `[i] type=...` line per block, either the "DID include a thinking block" or "did NOT include a thinking block" line, and the joined answer; the parse cell prints the JSON fields; the cost cell prints `this single call cost approximately $...` and the 1,000-complaint projection; the answer-key cell prints the analyst label, the model fields, and `category AGREES/DIFFERS` and `severity AGREES/DIFFERS`.

A `DIFFERS` on category is expected for this first complaint and is the teaching point (see the notebook's closing note). A `ValueError: no JSON object found` in the parse cell is a real failure: check `stop_reason` first.

## Talk track (under two minutes)

Say: "One call, read every field. There is no API key: the client gets an Entra token from your az login session. The answer is a list of blocks, not a string, so we filter for text blocks instead of indexing content[0]. And stop_reason tells us whether the answer finished, which HTTP 200 never will."

Avoid saying: "this response shows the model is accurate" (agreement with one analyst label is not accuracy, and the prompt is deliberately mediocre) or "content[0] is the thinking block on Claude 5.5" (adaptive thinking decides per request; this run may or may not include one).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | 1. Authentication - there is no API key here | `import os` | Walks up to the repo root, adds `src/` to `sys.path`, pops `ANTHROPIC_API_KEY` from the environment | The removal message, if any | A leftover key variable produces a misleading 401 against a keyless endpoint | Optional `Removed ANTHROPIC_API_KEY ...`, then `repo root: ...` | Repo root not found: open the notebook from inside the repository |
| 1 | 1. Authentication, second code cell | `from fsi_workshop.clients import workshop_client` | `workshop_client("small")` resolves the role through `config/models.yaml` and builds an `AnthropicFoundry` client with a refreshing Entra `azure_ad_token_provider` (`src/fsi_workshop/clients.py`); no network call yet | `role 'small' resolves to deployment` | Labs never hard-code a deployment name; the role is the indirection | Deployment name, `hosting version`, input and output cost per Mtok, and a `NOTE:` line only if the role is downgraded | Config error: rerun 00-setup; key-credential assertion: unset the variable and restart the kernel |
| 2 | 2. The system prompt | `SYSTEM_PROMPT = """\` | Local string, printed | The missing category definitions and severity rubric | This prompt is mediocre on purpose; notebook 05 fixes it | The system prompt text | None: local only |
| 3 | 3. Wrapping untrusted text | `from fsi_workshop.data import load_dataset` | Loads `data/synthetic/complaints.jsonl` via `load_dataset`, wraps row 0 in `<complaint>` tags with an "untrusted customer text" label | The delimiter and the label | Delimiters give structure, not security; real defence is app-layer (notebooks 26-29) | `loaded N synthetic complaints` and the wrapped complaint | Dataset missing: `python -m fsi_workshop.cli generate-data` |
| 4 | 4. The call | `from fsi_workshop.telemetry import timed` | One `client.messages.create` call, `max_tokens=400`, system prompt plus one user message; no `temperature`, `top_p` or `top_k`; no explicit `thinking` or `effort`; wall time measured with `timed()` | What is not in the call | Sampling parameters are gone on Claude 5.5; steer with the prompt and `output_config` | `completed in ... ms` | 401: `az login` again and check no key is set; 403: inference RBAC missing; 429: wait and re-run once |
| 5 | 5. Read the whole response | `print(f"id           {message.id}")` | Local reads of the response object | `stop_reason` | HTTP 200 with `stop_reason="max_tokens"` is a silent truncation | `id`, `model`, `role`, `stop_reason`, `stop_seq`, `usage input=... output=...` | If `stop_reason` is `max_tokens`, say so and show it as the lesson; the parse cell will likely fail |
| 6 | 6. The content list, and a bug most people ship | `for i, block in enumerate(message.content):` | Lists block types, checks for a `thinking` block, joins only `text` blocks | Whether a `thinking` block appeared | Filter by block type; never index by position | One `[i] type=...` per block, the thinking/no-thinking sentence, then the joined answer | Re-running the call cell may change the block list; that is the point |
| 7 | The failure, demonstrated | `first = message.content[0]` | Reads `content[0].text` blindly inside a `try` | Which branch printed | Unsafe code may not crash; it may silently return the wrong thing | `content[0] is a '<type>' block and .text returned:` plus a snippet (and a warning if not text), or `AttributeError: ...` | Either branch is a valid outcome; neither is a broken run |
| 8 | 7. Parse the result and cost it | `import json` | `parse_json_block` strips a code fence, finds the outermost braces, `json.loads` | The fields the prompt asked for | Parsing prose for JSON is fragile; structured outputs come later | One `key value` line per JSON field | `ValueError: no JSON object found`: check `stop_reason` and the raw answer |
| 9 | 7. Parse the result and cost it, second code cell | `from fsi_workshop.budget import estimate_usd` | `estimate_usd` multiplies usage by the per-Mtok prices in `config/models.yaml` | The 1,000-complaint line | Cost is an estimate from configured prices, not an invoice | `this single call cost approximately $...` and `at this rate, 1,000 complaints would cost about $...` | Zero cost: prices missing in `config/models.yaml` |
| 10 | 8. Compare against the answer key | `expected = row["expected"]` | Local comparison of category and severity against the analyst label | `category AGREES/DIFFERS` | Agreement is not accuracy; this complaint is a defensible tie | Analyst label fields, the model's category, severity and reportable, then `category` and `severity` AGREES or DIFFERS | None: local only |

## Room risks and fallback ladder

- 401 from a leftover `ANTHROPIC_API_KEY` or an expired `az login`: setup pops the key, so a 401 usually means the Entra session; `az login` on the project tenant.
- 403 when a learner lacks inference RBAC on the Foundry resource: confirm in preflight, not on the day.
- 429 if the whole room fires the call cell together; one call per learner keeps this low, stagger by table if it appears.
- The block list differs between learners (adaptive thinking). Present that as expected, not as inconsistency.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown.

## Questions for the room and evidence

- Which response fields does your current logging keep, and would it catch `stop_reason="max_tokens"`?
- Where in your codebase does something index `content[0]`?
- The analyst flagged `requires_human_review` and regulatory flags; the prompt never asked for them. Who notices that gap in production?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Messages API](../../02-messages-api.md). Known issue `temperature-removed-in-sdk-1x` in `config/known-issues.yaml` (sampling parameters rejected client-side and with HTTP 400 on the platform) backs the "no temperature" point; no open check for this notebook is listed in the plan.

## Cleanup

The notebook writes no files and creates no Azure resources. The T-15 runner writes an executed copy under `.artifacts/executed/`.

---
lab: 34
notebook: 09-foundry-agent-service/34-claude-agents-in-foundry.ipynb
mode: live-all
duration_min: 30
needs: [Claude Sonnet 5.5 deployment (role sonnet), optional gpt-5.5 or later control deployment (FSI_GPT_CONTROL_DEPLOYMENT; defaults to fsiws-gpt-judge), Foundry project endpoint with a data-plane role to create and run agents, Azure CLI read of the account's deployments in the resource group, foundry extra (azure-ai-projects), code interpreter and web search tools enabled for the project]
capacity: {rpm_per_learner: 6, itpm_per_learner: 12000, cold_start: false}
tasks: [HST-001]
zt: [AI_001, AI_118]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 34: Claude agents in Foundry Agent Service

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 30 minutes. The legacy assistants failure on Claude is the expected teaching outcome, not a fault. The capacity row is an estimate: server-side tool runs (code interpreter, web search) make model calls inside Foundry whose count and size the notebook does not print.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 34-claude-agents-in-foundry --timeout 300` once. Pass condition: the first cell prints `project endpoint: ...` and the inference-versus-project URL explanation; the Claude probe prints JSON with `create_status` 200 and a `run_status` other than `completed` (historically `failed` with `run_error_code` `invalid_deployment`); the control cell prints a GPT probe and the `deployment / create / run / error` table followed by either `Read the create column before the run column...` (both sides reproduced), `No same-project GPT-5.5+ control was available...` (only the Claude side is live evidence), or `This live result differs from the recorded reference result.`; the prompt-agent cells print `created: fsiws-nb34-fraud-analyst version N`, `model:` and `kind:`, then `status=completed outputs=[...]` and `tokens in/out=...` with a short answer; the tools agent prints a `function_call` in `outputs` and `tool calls:` JSON with an empty text; the quant and research agents print `status=completed` with a `code_interpreter_call` and a `web_search_call` respectively; the last cell lists the `fsiws-` agents with kind and model.

If the control cell prints `Skipped N GPT deployment(s) older than GPT-5.5`, that is policy, not an error. Confirm a gpt-5.5 control exists if you want the full contrast on screen.

## Talk track (under two minutes)

Say: "Foundry has two agent APIs on the same project endpoint. The legacy assistants API accepts a Claude agent with a 200 and then fails every run; the versioned agents API runs Claude, including server-side code interpreter and web search. Creation success is not evidence that an agent works. And every agent we create stays in the project as a versioned artefact an auditor can see."

Avoid saying: "the Foundry code interpreter is equivalent to Anthropic's code execution tool" (rejected in the notebook), "this makes the workload compliant" (it changes where the sandbox runs, not who owns the data), "Foundry runs the function tool for you" (it returns a `function_call`), or quoting a cost for server-side tools (none has been measured).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Note on deletion (first code cell) | `import json, os, sys` | Imports helpers from `src/fsi_workshop/foundry_agents.py`; `project_endpoint()` reads the configured project endpoint | The two URL shapes | Pointing the Agents SDK at the inference URL returns a misleading 404 | `project endpoint: ...` and the inference-versus-project lines | Missing endpoint: set `FOUNDRY_PROJECT_ENDPOINT` and re-run preflight; import error: install the `foundry` extra |
| 1 | 1. Legacy assistants incompatibility | `settings, models_cfg = get_config()` | `probe_assistants_api` on the `sonnet` deployment: raw REST `POST /assistants?api-version=v1` with an Entra project token, then a thread, a message and a run, polled up to 30 times at 2-second intervals | `create_status` 200 next to the run status and error code | Creation succeeds; the run does not. This is the expected negative result | JSON with `deployment`, `create_status: 200`, `assistant_id`, `run_status`, `run_error_code`, `run_error_message` | A 4xx at create: the identity lacks project rights, fix RBAC. A Claude run that completes: record it as a changed result for T24 and do not repeat the reference claim |
| 2 | 1. Legacy assistants incompatibility, second code cell | `resource_name = models_cfg.foundry.resource or (` | `az cognitiveservices account deployment list` on the resource group; keeps only GPT deployments whose model is gpt-5.5 or later (`require_gpt_judge`); probes the configured or first approved control the same way | The create column, then the run column | Same API, same project; only the GPT control runs | Optional `Skipped N ...` line, GPT probe JSON or the no-control lines, then the four-column table and one of the three verdict lines | `az` sign-in expired: `az login` on the project tenant. No control: the verdict line says so; say only the Claude side was reproduced |
| 3 | 2. The API that does work | `agent = create_prompt_agent(` | `PromptAgentDefinition` on the `sonnet` deployment; reuses a matching version by content hash in metadata or calls `agents.create_version`, then pins the endpoint to that version | `version` and `kind` | Agents are versioned records; the role, not a raw deployment name, picks the model | `created: fsiws-nb34-fraud-analyst version N`, `model: ...`, `kind: prompt` | `invalid_parameters`: an agent name with an underscore; permission errors: project role missing |
| 4 | 2. The API that does work, second code cell | `result = run_agent(` | `get_openai_client(agent_name=...)` then `responses.create(input=...)`; errors are captured in the result, not raised | `status=` and the answer | This is the path that runs Claude | `status=completed outputs=[...]`, `tokens in/out=...`, a short classification and action | `status=failed` with `ERROR: ...`: read the code; 429 means wait and re-run once |
| 5 | 3. Server-side tools on a Claude agent | `RISK_TOOL = {` | Creates `fsiws-nb34-tools` with one strict function tool (`additionalProperties: False`), then one run | `function_call` and the empty text | Foundry hands the call back to you; it does not execute it | Summary with `function_call` in `outputs`, `tool calls:` JSON naming `get_transaction_risk` with the `txn_id` argument, the fixed note | A text answer with no call: the model answered without the tool; show it as a finding |
| 6 | 3. Server-side tools, after the code interpreter note | `create_prompt_agent(` (instructions start `"You are an FSI quantitative analyst.`) | Creates `fsiws-nb34-quant` with `code_interpreter` on an auto container, then one run; the session carries its own charge beyond tokens | `code_interpreter_call` in `outputs` | The sandbox runs inside Foundry, not at Anthropic | Summary with a code interpreter call, then up to 900 characters showing the code and a volatility figure | Tool not enabled for the project: an error in the summary; skip to the next cell and say what was not shown |
| 7 | Why this matters for a bank | `create_prompt_agent(` (instructions start `"You are an FSI research analyst.`) | Creates `fsiws-nb34-research` with `web_search`, then one run about current US Basel III endgame status | `web_search_call` and whether the answer says it came from the web | Web results are external content; label them as such | Summary with a web search call, then up to 700 characters of cited answer | Web search unavailable or blocked by policy: an error in the summary; say it was not shown |
| 8 | 4. What is now in your project | `for entry in list_workshop_agents():` | Lists every project agent whose name starts with `fsiws-`, with kind and model | The four `fsiws-nb34-...` rows | An auditor can see what exists, which version and which model | One row per workshop agent: name, kind, model | Empty list: wrong project endpoint; other teams' `fsiws-` agents may also appear in a shared project |

## Room risks and fallback ladder

- Everyone in a shared project uses the same agent names; the helper reuses a matching version, so the room does not multiply prompt agents, but each assistants probe adds a legacy assistant.
- Server-side tools add model calls and charges that the notebook does not print; staggering the quant and research cells keeps Sonnet 5.5 under its RPM and ITPM.
- Code interpreter sessions carry a session charge; concurrent conversations create separate sessions.
- The GPT contrast depends on a gpt-5.5 or later control in the same resource; without it, only the Claude half is live evidence.
- Sonnet 5.5 quota exhausted: the concept doc allows Haiku 5.5 (role `small`) for the agent runs.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown. Minimum live path when time is short: the assistants probe and the fraud-analyst run; the safe stop is after that run returns `status=completed`.

## Questions for the room and evidence

- Which API would your platform team have picked first, and how late would they have found out?
- Name the error code the Claude assistant run returns, and why "creation succeeded" is not evidence.
- Which of function, code interpreter and web search execute inside Foundry rather than in your process?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Foundry Agent Service](../../10-foundry-agent-service.md). Related known issue: `assistants-api-rejects-claude` in `config/known-issues.yaml` (do not "fix" the failure in this notebook). No open check for notebook 34 is listed in the plan's "Open checks for the live run".

## Cleanup

No local files are written apart from the T-15 runner's executed copy under `.artifacts/executed/`. Azure resources created and deliberately not deleted: prompt agents `fsiws-nb34-fraud-analyst`, `fsiws-nb34-tools`, `fsiws-nb34-quant` and `fsiws-nb34-research` (new versions only when their content changes), and one legacy assistant named `fsiws-assistants-probe-<deployment>` per probe run, for Claude and the GPT control. Code interpreter sessions expire on their own. See the [inventory](../../delivery/cleanup.md); note that it lists these names with an `fsi-` prefix, while the helper creates them with `fsiws-`.

---
lab: 30
notebook: 08-claude-agent-sdk/30-agent-sdk-on-foundry.ipynb
mode: demo-then-hands-on
duration_min: 30
needs: [Claude Opus 5.5 deployment (role opus; the Agent SDK model), Claude Sonnet 5.5 and Haiku 5.5 deployments (roles sonnet and small, pinned as harness aliases), Entra inference RBAC, Azure CLI profile whose default tenant matches AZURE_TENANT_ID (or WORKSHOP_AGENT_SDK_AZURE_CONFIG_DIR), agent-sdk extra with the bundled Claude Code CLI]
capacity: {rpm_per_learner: 2, itpm_per_learner: 35000, cold_start: true}
tasks: [ORC-001, ORC-002]
zt: [AI_006]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 30: Claude Agent SDK on Microsoft Foundry

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 30 minutes. The cost figures in the notebook's markdown (about 32,000 input-related tokens for a cold session) are a history reference recorded before the 5.5 refresh; the live cell prints its own numbers.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 30-agent-sdk-on-foundry --timeout 300` once. Pass condition: the bootstrap prints `repo root: ...`, `claude_agent_sdk version: ...` and `Claude Code CLI: <path>` (not `NOT FOUND`); the environment cell prints `Messages API deployment: ...`, one `Agent SDK <NAME>: ...` line per variable (including `CLAUDE_CODE_USE_FOUNDRY: 1` and the three `ANTHROPIC_DEFAULT_*_MODEL` lines, with the resource locator shown as `<set>`), `Legacy gateway variables absent: PASS`, `API-key variables that would take precedence over Entra ID: none (PASS)` and the token-lifetime line; the source cell prints `cost_demo`; the cost cell prints the JSON `{"runs": [...]}` with two runs (`cold` and `second-session-same-cwd`), then a four-column comparison headed `path`, `input_related_tokens`, `cache_read_input_tokens`, `total_cost_usd`, with the `~300` Messages API baseline row and one `Agent SDK ...` row per run.

If the environment cell raises a tenant mismatch, the Azure CLI profile's default tenant differs from `AZURE_TENANT_ID`: point `WORKSHOP_AGENT_SDK_AZURE_CONFIG_DIR` at a profile signed in with `az login --tenant <tenant>` before the session.

## Talk track (under two minutes)

Say: "The Agent SDK drives the Claude Code runtime, and that runtime has a native Foundry mode: `CLAUDE_CODE_USE_FOUNDRY=1` plus the resource, signed in through the Azure credential chain, refreshing its own tokens. We pin its Opus, Sonnet and Haiku aliases to our real deployment names. Then we look at what a one-line question costs through the harness compared with a direct Messages API call."

Avoid saying: "the harness costs exactly 100x" or quoting the markdown's reference token count as today's number (it is history; read the live row), and "the second session is always cheap" (cache reuse depends on a short gap and the same working directory; the comparison row shows what happened).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario (first code cell) | `import inspect, json, os, shutil, subprocess, sys` | Finds the repo root, removes `ANTHROPIC_API_KEY` and `ANTHROPIC_FOUNDRY_API_KEY`, imports `claude_agent_sdk`, then `find_claude_cli()` in `src/fsi_workshop/agent_sdk_demos.py` looks for the wheel's `_bundled` binary first | `Claude Code CLI:` path | The wheel ships its own CLI; no Node install | `repo root: ...`, `claude_agent_sdk version: ...`, `Claude Code CLI: <path>` | `RuntimeError` about the SDK or CLI: `pip install -e ".[notebooks,agent-sdk]"`, restart the kernel |
| 1 | Example scenario, second code cell | `from fsi_workshop.auth import agent_sdk_env` | Builds the `small` Messages API client (no call made) and `agent_sdk_env(set_process=False)` from `src/fsi_workshop/auth.py`: native Foundry block, `ANTHROPIC_MODEL` set to the `opus` deployment, alias pins from the `opus`, `sonnet` and `small` roles, a tenant check on the CLI profile; asserts no legacy gateway variables | `Legacy gateway variables absent: PASS` and the API-key line | Key variables would silently beat Entra ID, so we remove them | `Messages API deployment: ...`, the `Agent SDK ...` lines with locators masked as `<set>`, `... PASS`, `none (PASS)`, token-lifetime line | Tenant-mismatch error: set `WORKSHOP_AGENT_SDK_AZURE_CONFIG_DIR` to a correctly signed-in profile; `AssertionError` naming a legacy variable: the helper changed, stop and report |
| 2 | Read the SDK code before you run it | `print(inspect.getsource(cost_demo))` | Local only: prints the `cost_demo` coroutine | `_query_once` is called twice | Read the SDK call before the subprocess hides it | The source of `cost_demo` | None needed: local only |
| 3 | Prominent cost finding - the harness is expensive | `result = subprocess.run([sys.executable, "-m", "fsi_workshop.agent_sdk_demos", "cost"]` | A child Python process runs two `query()` sessions in the same working directory, each with `max_turns=1`, `allowed_tools=[]`, `max_budget_usd=0.12`, `setting_sources=[]`, on the `opus` deployment; 240-second time-out | The cold row's input-related tokens against the `~300` baseline, then the second row's `cache_read_input_tokens` | The harness is the right trade only when you need sessions, tools, permissions or subagents | The raw JSON with two runs (label, answer, cost, usage, session id), then the header row, the baseline row and two `Agent SDK cold ...` and `Agent SDK second-session-same-cwd ...` rows | `Agent SDK cost demo failed` with the stderr tail: read it for 429, tenant or 401 errors; 429 means the room cued cold starts together, so stagger and re-run once |

## Room risks and fallback ladder

- Simultaneous cold starts saturate the deployment: each learner's first session writes the whole harness to cache. Do not cue the cost cell in unison; stagger by table. Known issue `agent-sdk-cold-start-saturates-deployment` (its measured numbers are history and must be remeasured on the 5.5 models).
- Tenant mismatch: the native runtime's Azure CLI credential ignores `AZURE_TENANT_ID` and uses the profile's default tenant; the helper raises early rather than letting the loop return a token-tenant 400.
- The child process has a 240-second time-out; an overloaded host or a slow first token can exceed it.
- A break of more than a few minutes between learners' runs returns the cache to cold, so the second row may not show reuse.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (the harness cost was not measured today; only the environment and the SDK source were shown).

## Questions for the room and evidence

- Which of your planned workloads need sessions, tools, permissions or subagents, and which are one-shot prompts that belong on the Messages API?
- How would you budget a room or a batch job where every first session is a cold start?
- Where in your estate would a stray `ANTHROPIC_API_KEY` override Entra ID without anyone noticing?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Agent SDK](../../09-agent-sdk.md). Open check for the live run: `agent_sdk_env()` now returns the native Foundry block; the old cell read `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN` and `ANTHROPIC_SMALL_FAST_MODEL` and would have raised `KeyError`, so T24 must confirm the rewritten environment cell. Related known issue: `agent-sdk-cold-start-saturates-deployment` in `config/known-issues.yaml`.

## Cleanup

No files in the repository and no Azure resources are created. The Claude Code runtime normally keeps its own session transcripts in the user's local Claude Code data folder, outside the repository (not inspected by this notebook). The T-15 runner writes an executed copy under `.artifacts/executed/`.

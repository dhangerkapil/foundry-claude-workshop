---
lab: 32
notebook: 08-claude-agent-sdk/32-permissions-and-hooks.ipynb
mode: demo-then-hands-on
duration_min: 35
needs: [Claude Opus 5.5 deployment (role opus; the Agent SDK model), Claude Sonnet 5.5 and Haiku 5.5 deployments (alias pins), Entra inference RBAC, Azure CLI profile whose default tenant matches AZURE_TENANT_ID, writable .artifacts/ folder, data/synthetic folder, agent-sdk extra with the bundled Claude Code CLI]
capacity: {rpm_per_learner: 3, itpm_per_learner: 35000, cold_start: true}
tasks: [ORC-003, ORC-004]
zt: [AI_184, AI_188]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 32: Permissions, hooks and sandbox boundaries

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 35 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 32-permissions-and-hooks --timeout 300` once. Pass condition: the bootstrap prints `repo root: ...`, `claude_agent_sdk version: ...` and `Claude Code CLI: <path>`; the source cell prints `permissions_demo`; the run cell prints the raw JSON, then `answer: ...` (naming the unexplained high expected monthly inbound volume from the case note), `total_cost_usd: ...`, `audit event count: N` (at least 4), `cwd: ...` ending in `.artifacts/agent-sdk-sandbox`, `add_dirs: [...]` pointing at `data/synthetic`, `permission mode exercised: default`, `tools configured as disallowed: ['Write', 'Edit', 'MultiEdit', 'Bash']`, `denied callback exercised for: ['Write']`, the fixed `Other SDK modes exist, ...` line and the `sandbox note: ...` line.

Know before you present: the first four audit events, and the `Write` denial, come from a deterministic exercise in which the helper calls its own `can_use_tool` and hook functions directly before the live run. They show the policy code works; they are not evidence that the model tried to write. The live run may auto-approve `Read` without consulting `can_use_tool` (the helper's comment says so).

## Talk track (under two minutes)

Say: "Governance for an SDK agent is code we own: a `can_use_tool` callback that allows reads and denies writes and shell, PreToolUse and PostToolUse hooks that write an audit trail, a disallowed-tools list, and a working directory. The agent reads one prepared synthetic case note and answers. `cwd` and `add_dirs` bound what the runtime looks at; they are not an operating-system security boundary."

Avoid saying: "the model tried to write and we blocked it" (the denial shown is the deterministic exercise), "this notebook tests every permission mode" (only `default` is exercised), or "`cwd` sandboxes the agent" (use OS, container or IAM isolation for that).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario (first code cell) | `import inspect, json, os, shutil, subprocess, sys` | Finds the repo root, removes API-key variables, imports `claude_agent_sdk` and `find_claude_cli()` from `src/fsi_workshop/agent_sdk_demos.py` | `Claude Code CLI:` path | Same bootstrap as notebooks 30-31 | `repo root: ...`, `claude_agent_sdk version: ...`, `Claude Code CLI: <path>` | `RuntimeError` about the SDK or CLI: `pip install -e ".[notebooks,agent-sdk]"`, restart the kernel |
| 1 | Read the SDK code before you run it | `print(inspect.getsource(permissions_demo))` | Local only: prints the coroutine | `can_use_tool`, the `hooks` dict, the deterministic-exercise comment, `disallowed_tools` and `permission_mode="default"` | The policy is plain code you can review and test | The source of `permissions_demo` | None needed: local only |
| 2 | Read the SDK code before you run it, second code cell | `result = subprocess.run([sys.executable, "-m", "fsi_workshop.agent_sdk_demos", "permissions"]` | A child process writes `.artifacts/agent-sdk-sandbox/case-note.txt`, runs the deterministic callback and hook exercise, then one `query()` with `tools=["Read"]`, `allowed_tools=[]`, `disallowed_tools` for Write, Edit, MultiEdit and Bash, `can_use_tool`, PreToolUse and PostToolUse hooks with `include_hook_events=True`, `cwd` set to the sandbox, `add_dirs=[data/synthetic]`, `max_turns=3`, `max_budget_usd=0.12`, on the `opus` deployment | `audit event count` and `denied callback exercised for` | The deny is real policy code; whether the live run consulted it depends on the runtime's own auto-approvals | Raw JSON (answer, cost, usage, audit list, cwd, add_dirs, mode, disallowed tools, denied tools), then the labelled lines listed under Before, and the two fixed notes | `Agent SDK permissions demo failed` plus the stderr tail: 429 means stagger the room; tenant or 401 errors go back to the Agent SDK sign-in; an empty or off-topic answer means the `Read` did not happen, so read the audit list in the JSON |

## Room risks and fallback ladder

- Each learner's session is a cold harness start on the `opus` deployment; do not cue the run cell in unison (known issue `agent-sdk-cold-start-saturates-deployment`).
- Learners may read the `Write` denial as a model action; correct that on the spot, it is the deterministic exercise.
- `.artifacts/` must be writable on each learner's machine; synced or read-only folders fail the case-note write.
- 240-second child-process time-out on a slow host.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (the live `Read` and the hook events from a real run were not shown; only the policy code and its deterministic exercise were).

## Questions for the room and evidence

- Which tools would your governance team allow by default, and which need an external approval record?
- Where would the hook audit trail go in your estate, and who reads it?
- What isolation would you put around the agent process, given that `cwd` is not a security boundary?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Agent SDK](../../09-agent-sdk.md). Durable maker-checker approval is notebook 24. No open check for notebook 32 is listed in the plan's "Open checks for the live run"; related known issue: `agent-sdk-cold-start-saturates-deployment` in `config/known-issues.yaml`.

## Cleanup

The notebook writes `.artifacts/agent-sdk-sandbox/case-note.txt` (synthetic, local, ignored). No Azure resources are created. The T-15 runner also writes an executed copy under `.artifacts/executed/`.

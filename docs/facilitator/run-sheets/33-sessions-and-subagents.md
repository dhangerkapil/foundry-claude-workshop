---
lab: 33
notebook: 08-claude-agent-sdk/33-sessions-and-subagents.ipynb
mode: demo-then-hands-on
duration_min: 30
needs: [Claude Opus 5.5 deployment (role opus; the Agent SDK model), Claude Sonnet 5.5 and Haiku 5.5 deployments (alias pins), Entra inference RBAC, Azure CLI profile whose default tenant matches AZURE_TENANT_ID, writable .artifacts/ folder, agent-sdk extra with the bundled Claude Code CLI]
capacity: {rpm_per_learner: 1, itpm_per_learner: 35000, cold_start: true}
tasks: [ORC-004]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 33: Sessions, plugins and subagents

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 30 minutes. The notebook makes one bounded `query()` call; the subagent, plugin, skill and resume/fork options are constructed, but no subagent handoff and no forked second call are executed.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 33-sessions-and-subagents --timeout 300` once. Pass condition: the bootstrap prints `repo root: ...`, `claude_agent_sdk version: ...` and `Claude Code CLI: <path>`; the source cell prints `sessions_demo`; the run cell prints the raw JSON, then `answer: ...` (one sentence on keeping subagents read-only), `session_id: ...` (a non-empty id), `total_cost_usd: ...`, `subagents: ['fraud-reviewer']`, `filesystem SKILL.md: ...` ending in `.artifacts/agent-sdk-project/.claude/skills/fsi-audit-skill/SKILL.md`, `skills option: ['fsi-audit-skill']`, `setting_sources: ['project']`, `plugin path: ...` ending in `.artifacts/agent-sdk-plugin`, `prepared resume: ...` (the same id as `session_id`) and `prepared fork_session: True`.

## Talk track (under two minutes)

Say: "Sessions, subagents, plugins and skills are all options on the same SDK call. We define a read-only fraud-review subagent with no tools, point at a local plugin folder, load one filesystem skill from the project's `.claude/skills/` folder, and load only project settings, nothing from the user's machine. Then we prepare, but do not send, a resume that forks the session."

Avoid saying: "the subagent ran" or "we resumed the session" (both are constructed, not executed, to keep the lab budget controlled), "the skill was applied" (the run does not check for it), or "a long session needs a re-minted token" (native Foundry mode refreshes it).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario (first code cell) | `import inspect, json, os, shutil, subprocess, sys` | Finds the repo root, removes API-key variables, imports `claude_agent_sdk` and `find_claude_cli()` from `src/fsi_workshop/agent_sdk_demos.py` | `Claude Code CLI:` path | Same bootstrap as notebooks 30-32 | `repo root: ...`, `claude_agent_sdk version: ...`, `Claude Code CLI: <path>` | `RuntimeError` about the SDK or CLI: `pip install -e ".[notebooks,agent-sdk]"`, restart the kernel |
| 1 | Read the SDK code before you run it | `print(inspect.getsource(sessions_demo))` | Local only: prints the coroutine | `AgentDefinition(... tools=[], permissionMode="plan", maxTurns=1)`, `plugins=[...]`, `skills=["fsi-audit-skill"]`, `setting_sources=["project"]`, `resume=`, `fork_session=True` | Each helper gets its own instructions and tool limits; settings inheritance is a choice | The source of `sessions_demo` | None needed: local only |
| 2 | Read the SDK code before you run it, second code cell | `result = subprocess.run([sys.executable, "-m", "fsi_workshop.agent_sdk_demos", "sessions"]` | A child process writes a plugin folder and a `SKILL.md` under `.artifacts/`, then one `query()` with the `fraud-reviewer` agent definition, the local plugin, the skill, `setting_sources=["project"]`, `cwd` set to the prepared project folder, `allowed_tools=[]`, `max_turns=1`, `max_budget_usd=0.12`, on the `opus` deployment; finally builds (does not send) resume options with `fork_session=True` | `session_id` and `prepared resume` match | Resume and fork are options on the next call; we stop before spending it | Raw JSON, then the labelled lines listed under Before | `Agent SDK sessions demo failed` plus the stderr tail: 429 means stagger the room; tenant or 401 errors go back to the Agent SDK sign-in; `session_id: None` means no `ResultMessage` arrived, so read the stderr |

## Room risks and fallback ladder

- Each learner's session is a cold harness start on the `opus` deployment; do not cue the run cell in unison (known issue `agent-sdk-cold-start-saturates-deployment`).
- Learners may assume the subagent or the fork ran; the notebook's closing note says they did not.
- Skills must sit in `.claude/skills/<name>/SKILL.md` to be discovered; a plain `skills/` folder is ignored silently (known issue `agent-sdk-skills-dot-claude-path`, shown in notebook 36).
- `.artifacts/` must be writable on each learner's machine.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (no session id was produced today; the options were only read in source).

## Questions for the room and evidence

- Which helpers in your design truly need their own agent definition, and which are just functions?
- What should a resumed or forked session be allowed to inherit, and who decides?
- How would you version and review a skill file before it reaches production agents?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Agent SDK](../../09-agent-sdk.md). No open check for notebook 33 is listed in the plan's "Open checks for the live run"; related known issues: `agent-sdk-cold-start-saturates-deployment` and `agent-sdk-skills-dot-claude-path` in `config/known-issues.yaml`.

## Cleanup

The notebook writes `.artifacts/agent-sdk-plugin/README.md` and `.artifacts/agent-sdk-project/.claude/skills/fsi-audit-skill/SKILL.md` (synthetic, local, ignored). No Azure resources are created. The T-15 runner also writes an executed copy under `.artifacts/executed/`.

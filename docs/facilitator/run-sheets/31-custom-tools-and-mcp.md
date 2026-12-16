---
lab: 31
notebook: 08-claude-agent-sdk/31-custom-tools-and-mcp.ipynb
mode: demo-then-hands-on
duration_min: 30
needs: [Claude Opus 5.5 deployment (role opus; the Agent SDK model), Claude Sonnet 5.5 and Haiku 5.5 deployments (alias pins), Entra inference RBAC, Azure CLI profile whose default tenant matches AZURE_TENANT_ID, synthetic fraud_alerts dataset, agent-sdk extra with the bundled Claude Code CLI]
capacity: {rpm_per_learner: 3, itpm_per_learner: 35000, cold_start: true}
tasks: [ORC-003]
zt: [AI_184, AI_188]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 31: Streaming client and in-process MCP tools

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 30 minutes.

## Before (T-15)

Run `python scripts/run_notebooks.py --match 31-custom-tools-and-mcp --timeout 300` once. Pass condition: the bootstrap prints `repo root: ...`, `claude_agent_sdk version: ...` and `Claude Code CLI: <path>`; the setup cell prints `model: ...` (the `opus` deployment) and `fraud alerts: N` with N greater than zero; the source cell prints `streaming_mcp_demo`; the run cell prints the raw JSON (answer, cost, usage, result, `terminal_reason`, errors, context), then `answer: ...`, `total_cost_usd: ...`, `context totalTokens: ...`, `context autoCompact: ...` and the fixed `compaction/context-editing: ...` line. A good answer names the alert's pattern and a recommended action; an answer that ignores the alert means the tool was not called, so check the JSON before the session.

## Talk track (under two minutes)

Say: "We add one read-only tool, served by an MCP server that lives inside our own Python process, and pre-approve it with `allowed_tools` so the agent can call it without a permission prompt. That is auto-approval, not a restriction: this helper does not set `tools`, so the runtime's default built-in tools are still available, and 'use only the provided MCP tool' is an instruction in the system prompt, not an enforced policy. Narrowing the built-in set takes an explicit `tools=` list and `disallowed_tools`, which notebook 32 shows (`tools=["Read"]`). `ClaudeSDKClient` keeps a streaming session open, and `get_context_usage()` lets us see how much of the context window the harness is using and whether autocompact is on."

Avoid saying: "this run demonstrates compaction or context editing" (the cell states it does not reach the 50,000-token trigger and exposes no context-editing option) or "an in-process MCP tool is a security boundary" (it runs with the notebook's own permissions), or "the agent can only use this one tool" / "the agent cannot browse the repository" (`allowed_tools` auto-approves; it does not remove the built-in tools).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Example scenario (first code cell) | `import inspect, json, os, shutil, subprocess, sys` | Finds the repo root, removes API-key variables, imports `claude_agent_sdk` and `find_claude_cli()` from `src/fsi_workshop/agent_sdk_demos.py` | `Claude Code CLI:` path | Same bootstrap as notebook 30 | `repo root: ...`, `claude_agent_sdk version: ...`, `Claude Code CLI: <path>` | `RuntimeError` about the SDK or CLI: `pip install -e ".[notebooks,agent-sdk]"`, restart the kernel |
| 1 | Example scenario, second code cell | `from fsi_workshop.auth import agent_sdk_env` | `agent_sdk_env()` with its default `set_process=False` and tenant check; local load of the synthetic `fraud_alerts` dataset | `model:` | The harness model is the `opus` role | `model: ...`, `fraud alerts: N` | Tenant mismatch: fix the Agent SDK Azure CLI profile; dataset error: `python -m fsi_workshop.cli generate-data` |
| 2 | Read the SDK code before you run it | `print(inspect.getsource(streaming_mcp_demo))` | Local only: prints the coroutine | `@tool("get_fraud_alert"`, `create_sdk_mcp_server` and `allowed_tools=["mcp__fsi-datasets__get_fraud_alert"]` | One narrow tool, pre-approved by its MCP-qualified name; `allowed_tools` skips the permission prompt for it but does not remove the default built-in tools (no `tools=` is set) | The source of `streaming_mcp_demo` | None needed: local only |
| 3 | Read the SDK code before you run it, second code cell | `result = subprocess.run([sys.executable, "-m", "fsi_workshop.agent_sdk_demos", "streaming-mcp"]` | A child process opens `ClaudeSDKClient` with the in-process MCP server, `max_turns=3`, `max_budget_usd=0.12`, `setting_sources=[]`; sends one query naming the first alert id; reads `receive_response()` then `get_context_usage()`. The helper replaces the word "production" with "customer-impacting" in the answer text before printing | `context totalTokens` and `context autoCompact` | The SDK reports context and autocompact state; this short run does not compact anything | Raw JSON, then `answer: ...`, `total_cost_usd: ...`, `context totalTokens: ...`, `context autoCompact: ...`, the fixed compaction line | `Agent SDK streaming MCP demo failed` plus the stderr tail: 429 means stagger the room; tenant or 401 errors go back to the Agent SDK sign-in; otherwise read `terminal_reason` and `errors` in the JSON before re-running |

## Room risks and fallback ladder

- Each learner's session is a cold harness start on the `opus` deployment; do not cue the run cell in unison (known issue `agent-sdk-cold-start-saturates-deployment`).
- The tool tolerates a malformed id by falling back to the first alert, so a wrong-looking answer may still be "valid"; check the JSON's `answer` against the alert.
- 240-second child-process time-out on a slow host.
- Tenant mismatch on the Agent SDK's Azure CLI profile, as in notebook 30.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (the streaming session and tool call were not run; only the tool and server definitions were read).

## Questions for the room and evidence

- Which data in your workflow would you expose as one narrow tool rather than as file or network access?
- Who reviews the tool allow-list, and where does it live?
- What would you alert on: context size, cost per session, or turn count?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Agent SDK](../../09-agent-sdk.md). No open check for notebook 31 is listed in the plan's "Open checks for the live run"; related known issue: `agent-sdk-cold-start-saturates-deployment` in `config/known-issues.yaml`.

## Cleanup

No files in the repository and no Azure resources are created. The T-15 runner writes an executed copy under `.artifacts/executed/`.

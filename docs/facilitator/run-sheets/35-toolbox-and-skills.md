---
lab: 35
notebook: 09-foundry-agent-service/35-toolbox-and-skills.ipynb
mode: demo-then-hands-on
duration_min: 30
needs: [Claude Sonnet 5.5 deployment (role sonnet), Foundry project endpoint with a data-plane role to read toolboxes, connections and skills and to create and run agents, toolbox fsiws-claude-toolbox provisioned by scripts/provision_foundry_agents.py, Entra-authenticated project connection named in FSI_TOOLBOX_MCP_CONNECTION (AAD or AgenticIdentityToken_Preview), Azure AI Search connection and the fraud-patterns-index index (FSI_TOOLBOX_SEARCH_INDEX), foundry extra (azure-ai-projects)]
capacity: {rpm_per_learner: 4, itpm_per_learner: 10000, cold_start: false}
tasks: [HST-001]
zt: [AI_001, AI_118]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 35: Toolbox and Skills for Claude agents

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 30 minutes. Only one cell calls the model (a grounded agent run whose MCP turns happen inside Foundry); the capacity row is an estimate because the notebook does not print per-turn sizes. Skill creation is blocked on the validation project by a storage prerequisite (HTTP 403), so the skills section shows the real state, not a happy path.

## Before (T-15)

The facilitator prerequisites come first: create the Entra-authenticated project connection to the toolbox MCP endpoint, set `FSI_TOOLBOX_MCP_CONNECTION` in `.env`, and run `python scripts/provision_foundry_agents.py`. Check its exit code: the script creates the skill before the toolbox and stops with `PROVISION FAILED` (exit code 2) when the skill create fails, so on a project with the storage 403 it may never create or update `fsiws-claude-toolbox`. Confirm the toolbox exists (`python scripts/provision_foundry_agents.py --list`) before the session.

Then run `python scripts/run_notebooks.py --match 35-toolbox-and-skills --timeout 300` once. Pass condition: the first cell prints `toolbox MCP endpoint:` with a URL ending `/toolboxes/fsiws-claude-toolbox/mcp?api-version=v1`; the toolbox cell prints `toolboxes:` with `fsiws-claude-toolbox (default version N)`, the `versions [...], serving default N` line and the version JSON; the connection cell prints `connection '<name>': credential type AAD` (or `AgenticIdentityToken_Preview`), the MCP tool JSON with the connection id shortened to `.../<last segment>`, and the `Fields NOT present, on purpose:` lines; the grounded run prints `status=completed outputs=[...]` followed by `tokens in/out=...` (not by an `ERROR:` line) and an answer; the output-types cell prints `mcp_list_tools present: True` and `mcp_call count:` of at least 1 (a `WARNING: no tool call happened...` line means the answer is model recall). Those types only show that MCP use was attempted: a completed response can still carry a failed `mcp_call`, which the summary prints as `status=completed outputs=[... 'mcp_call'] ERROR: <tool>: <error>`. In your T-15 run, also add a scratch cell `print(grounded.ok, grounded.tool_calls)` and confirm `True` with every call's `error` empty, then check the answer against what the search returned; the skills cell prints `skills in project:` and `skills attached to fsiws-claude-toolbox -> [...]`; the last cell prints `tools in this toolbox: [...]` and the `tool_search is deliberately absent` line.

## Talk track (under two minutes)

Say: "A Toolbox lives in the Foundry project and is exposed over MCP, so a Claude agent, or any MCP client, can use it. The agent stores a reference to an Entra-authenticated project connection, never a token. The output types `mcp_list_tools`, then `mcp_call`, show the agent tried to use the toolbox; they do not prove it got anything back. A grounded answer needs a run with no `ERROR:` line, successful tool calls, and an answer that matches what the search returned. Skills are versioned procedures exposed as MCP resources; tools are what the model may call."

Avoid saying: "the skill is attached and working" (skill creation is blocked by the storage prerequisite on the validation project; read the attached list), "the toolbox enforces approval" (the helper sets `require_approval` to `never`, and known issue `foundry-toolbox-approval-not-enforced` applies), "a new toolbox version goes live automatically" (it does not; promotion is explicit), or "an `mcp_call` in the output proves the answer is grounded" (a failed call still appears as `mcp_call`).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Before you start (first code cell) | `import json, os, sys` | Imports helpers from `src/fsi_workshop/foundry_agents.py`; `toolbox_mcp_url` builds the project's toolbox MCP URL | The `?api-version=v1` suffix | Without it the endpoint answers a 400 that never mentions versions | `toolbox MCP endpoint:`, the URL, the suffix warning lines | Missing endpoint: set `FOUNDRY_PROJECT_ENDPOINT`; import error: install the `foundry` extra |
| 1 | 1. What is already in the project | `client = project_client()` | Lists toolboxes, reads `fsiws-claude-toolbox`'s `default_version`, lists its versions and prints the default version as JSON | `serving default N` against the version list | `create_version()` does not promote; check which version consumers get | `toolboxes:` with one line per toolbox, the versions-and-default line, the version JSON | 404 on the toolbox: provisioning did not create it (often because the skill step failed first); see Room risks |
| 2 | 2. Toolbox authentication - the part that costs an afternoon | `connection_name = os.getenv("FSI_TOOLBOX_MCP_CONNECTION", "").strip()` | Reads the connection metadata with `include_credentials=False`, refuses anything that is not Entra-authenticated, builds the MCP tool dict with `project_connection_id` and `require_approval` `never` | The absent `authorization`, `headers` and `description` fields | The agent stores only a reference; the service holds and refreshes the credential | `connection '<name>': credential type ...`, the tool JSON with a shortened connection id, the three `Fields NOT present` lines | `RuntimeError` about `FSI_TOOLBOX_MCP_CONNECTION`: set it in `.env`; `must use Entra authentication`: replace the key-based connection |
| 3 | 3. A Claude agent calling the Toolbox | `create_prompt_agent(` | Creates or reuses `fsiws-nb35-grounded-fraud` on the `sonnet` deployment with the MCP tool, then one `responses.create` run; Foundry enumerates the toolbox and calls `azure_ai_search` | The answer and whether it says what the search returned | Ground every claim in the tool, or say the search returned nothing | `status=completed outputs=[...]`, `tokens in/out=...`, up to 1,200 characters of answer | `401` or `PermissionDenied` at enumeration: the connection identity lacks toolbox access; an `ERROR: ...` line, with `status=failed` or even with `status=completed` (a tool call failed inside a completed response): read the tool name and code, and treat the answer as ungrounded; 429: wait and re-run once |
| 4 | Reading the output types | `print("output types:", grounded.output_types)` | Local only: reads the flattened output types from the previous run | `mcp_list_tools present` and `mcp_call count`, then the summary line above for any `ERROR:` | Only `message` means the agent answered from recall; an `mcp_call` means a call was attempted, and it grounded the answer only if it succeeded (no `ERROR:`, `grounded.ok` is `True`) and the answer matches the retrieved evidence | `output types: [...]`, `mcp_list_tools present: True`, `mcp_call count: N` | Count 0 prints `WARNING: no tool call happened...`: show it as the failure a bank cares about. Count 1 or more with an `ERROR:` in the previous cell: the call failed; the answer is not grounded |
| 5 | 4. Skills - versioned procedure, not prompt text | `print("skills in project:")` | `list_skills` reads `client.skills.list()`; reads the skills attached to the served toolbox version | `skills attached to fsiws-claude-toolbox` | Skills are resources at `skill://<name>`, not tools; they never appear in `tools/list` | `skills in project:` with one name per line (may include skills stuck in `Creating`, or other teams' skills), the attached list (empty when the storage prerequisite blocked creation), the resources note | A 403 or 409 from skills is the known storage prerequisite, not a Claude limitation |
| 6 | 5. Tool search - measure before you add it | `print("tools in this toolbox:", [getattr(t, "type", "?") for t in (version.tools or [])])` | Local only: prints tool types from the served version, then closes the client | The absence of tool search | A zero-match tool search ends the agent run; with one tool it earns nothing | `tools in this toolbox: [...]` (the search tool type), the `tool_search is deliberately absent...` line | None needed: local only |

## Room risks and fallback ladder

- Provisioning order: the script creates the skill before the toolbox, so a storage 403 on the skill stops it before the toolbox exists. On a project with that prerequisite unmet, cells 1 to 6 have nothing to read; confirm the toolbox at T-15 or switch to demo-only from a project where it exists.
- Connection identity without toolbox access gives `401 PermissionDenied` at tool enumeration, inside the run, not at create.
- Grounding can silently fail: read the output types and the summary's `ERROR:` line before the answer. `mcp_call` in the output types is present even when the call failed (`status=completed` with an `ERROR:` line); only a run with no error (`grounded.ok` true) and an answer that matches the retrieved results counts as grounded.
- All learners share `fsiws-nb35-grounded-fraud`; the helper reuses the matching version, but concurrent runs share Sonnet 5.5 RPM and ITPM.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (no grounded MCP call was observed today; only the tool definition and authentication pattern were shown).

## Questions for the room and evidence

- Why can a Claude Agent SDK process on a laptop use the same Foundry Toolbox?
- Which MCP auth field does this lab use, which is rejected outright, and why is a stored raw token worse than a project connection?
- What would change control need to see for a skill, and why does immutability matter?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Foundry Agent Service](../../10-foundry-agent-service.md). Probes: [skills create](../../probes/2026-12-15-skills-create.md) and [toolbox zero match](../../probes/2026-12-15-toolbox-zero-match.md). Related known issues in `config/known-issues.yaml`: `skill-create-returns-500`, `toolbox-tool-search-ends-run`, `version-create-does-not-promote` and `foundry-toolbox-approval-not-enforced`. No open check for notebook 35 is listed in the plan's "Open checks for the live run".

## Cleanup

No local files are written apart from the T-15 runner's executed copy under `.artifacts/executed/`. Azure resources created and deliberately not deleted: prompt agent `fsiws-nb35-grounded-fraud` (a new version only when its content changes). The toolbox `fsiws-claude-toolbox`, the project connection and any skill stuck in `Creating` come from the facilitator's provisioning, not from this notebook; stuck skills cannot be removed. See the [inventory](../../delivery/cleanup.md); note that it lists the agent and toolbox with an `fsi-` prefix, while the code uses `fsiws-`.

---
lab: 35
notebook: 09-foundry-agent-service/35-toolbox-and-skills.ipynb
mode: demo-then-hands-on
duration_min: 30
needs: [Claude Sonnet 5.5 deployment (role sonnet), Foundry project access to read toolboxes and skills and run agents, ARM read access to project connections, toolbox fsiws-nb35-fraud-toolbox, RemoteTool fsiws-nb35-fraud-user-mcp (UserEntraToken), Search connection fsiws-nb35-fraud-search, index fsiws-nb35-fraud-patterns, foundry extra (azure-ai-projects)]
capacity: {rpm_per_learner: 4, itpm_per_learner: 10000, cold_start: false}
tasks: [HST-001]
zt: [AI_001, AI_118]
last_verified: null
by: claude
audience: facilitator
---

# Notebook 35: Toolbox and Skills for Claude agents

**Full notebook run pending.** On 17 December 2026 the first three code cells
and a direct MCP lookup passed without inference. The lookup returned the
workshop's synthetic card-testing definition. This verifies the retrieval path.
Section 3 still needs its own agent response and usage receipt. Duration is
30 minutes. Skill creation remains blocked by a package-storage HTTP 403.

## Before (T-15)

Use the dedicated notebook 35 resources. The general provisioning script targets
a different toolbox and tries to create a skill first. Leave it out of this setup.

1. On the workshop Search service, check `fsiws-nb35-fraud-patterns`. Its four
   records come from "Classify the pattern" in `scripts/provision_foundry_agents.py`.
   Use a string key `id` and searchable text fields `title` and `content`.
   The patterns are card testing, account takeover, first-party fraud and
   merchant compromise. Keep customer data out of this index.
2. Check the Entra Search connection `fsiws-nb35-fraud-search`. The reference
   setup gives the Foundry project and account identities read access to the
   schema and documents at this index only. The default version of
   `fsiws-nb35-fraud-toolbox` must serve one `azure_ai_search` tool named
   `fraud_pattern_search`, using this connection and index with simple text
   search. No skill or embedding deployment is required.
3. Set `FSI_TOOLBOX_MCP_CONNECTION=fsiws-nb35-fraud-user-mcp` in `.env`.
   This is the name of a `RemoteTool` connection with `UserEntraToken`,
   audience `https://ai.azure.com` and target
   `{project_endpoint}/toolboxes/fsiws-nb35-fraud-toolbox/mcp?api-version=v1`.
   The user needs permission to call the toolbox and read the connection in
   Foundry and Azure Resource Manager. The toolbox accesses Search through
   the separate Search connection.
4. Run the first three code cells. Check the served index and masked IDs.
   With the same signed-in identity, check MCP `tools/list`, then call
   `fraud_pattern_search` with a card-testing query. Expect repeated low-value
   authorisations, often below 2.00, in a narrow time window, frequently at one
   merchant. Stop before section 3 if the lookup fails.

For an authorised full run, use
`python scripts/run_notebooks.py --match 35-toolbox-and-skills --timeout 300`
once. Require `status=completed`, input and output token counts,
`mcp_list_tools present: True`, at least one `mcp_call`, and
`run and tool calls OK: True`. Compare the answer with the search result.
An error inside a completed response still fails the grounding check.
Check the attached skills list separately. An empty list is expected here.

## Talk track (under two minutes)

Say: "A Toolbox lives in the Foundry project and is exposed over MCP, so a Claude agent, or any MCP client, can use it. The agent stores a reference to an Entra-authenticated project connection, never a token. The output types `mcp_list_tools`, then `mcp_call`, show the agent tried to use the toolbox; they do not prove it got anything back. A grounded answer needs a run with no `ERROR:` line, successful tool calls, and an answer that matches what the search returned. Skills are versioned procedures exposed as MCP resources; tools are what the model may call."

Avoid saying: "the skill is attached and working" (skill creation is blocked by the storage prerequisite on the validation project; read the attached list), "the toolbox enforces approval" (the helper sets `require_approval` to `never`, and known issue `foundry-toolbox-approval-not-enforced` applies), "a new toolbox version goes live automatically" (it does not; promotion is explicit), or "an `mcp_call` in the output proves the answer is grounded" (a failed call still appears as `mcp_call`).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Before you start (first code cell) | `import json, os, sys` | Imports helpers from `src/fsi_workshop/foundry_agents.py`; `toolbox_mcp_url` builds the project's toolbox MCP URL | The `?api-version=v1` suffix | Without it the endpoint answers a 400 that never mentions versions | `toolbox MCP endpoint:`, the URL, the suffix warning lines | Missing endpoint: set `FOUNDRY_PROJECT_ENDPOINT`; import error: install the `foundry` extra |
| 1 | 1. What is already in the project | `client = project_client()` | Lists toolboxes, reads `fsiws-nb35-fraud-toolbox`'s `default_version`, lists its versions and prints the default version as JSON | `serving default N` against the version list | `create_version()` does not promote; check which version consumers get | `toolboxes:` with one line per toolbox, the versions-and-default line, the version JSON | For a 404, check the project, dedicated toolbox name and default version |
| 2 | 2. Toolbox authentication - the part that costs an afternoon | `connection_name = os.getenv("FSI_TOOLBOX_MCP_CONNECTION", "").strip()` | Reads metadata with `include_credentials=False`, checks the Entra type, RemoteTool category, target and ARM audience, then builds the MCP tool with `project_connection_id` and `require_approval` `never` | The absent `authorization`, `headers` and `description` fields | The agent stores only a reference; the service holds and refreshes the credential | `connection '<name>': credential type ...`, the tool JSON with a shortened connection id, the three `Fields NOT present` lines | `RuntimeError` about `FSI_TOOLBOX_MCP_CONNECTION`: set it in `.env`; If validation fails, check the Entra type and compare both metadata views with step 3 above |
| 3 | 3. A Claude agent calling the Toolbox | `create_prompt_agent(` | Creates or reuses `fsiws-nb35-grounded-fraud` on the `sonnet` deployment with the MCP tool, then one `responses.create` run; Foundry enumerates the toolbox and calls `azure_ai_search` | The answer and whether it says what the search returned | Ground every claim in the tool, or say the search returned nothing | `status=completed outputs=[...]`, `tokens in/out=...`, up to 1,200 characters of answer | `401` or `PermissionDenied` at enumeration: the connection identity lacks toolbox access; an `ERROR: ...` line, with `status=failed` or even with `status=completed` (a tool call failed inside a completed response): read the tool name and code, and treat the answer as ungrounded; for a 429, retain the receipt and stop |
| 4 | Reading the output types | `print("output types:", grounded.output_types)` | Local only: reads the flattened output types from the previous run | `mcp_list_tools present` and `mcp_call count`, then the summary line above for any `ERROR:` | Only `message` means the agent answered from recall; an `mcp_call` means a call was attempted, and it grounded the answer only if it succeeded (no `ERROR:`, `grounded.ok` is `True`) and the answer matches the retrieved evidence | `output types: [...]`, `mcp_list_tools present: True`, `mcp_call count: N` | Count 0 prints `WARNING: no tool call happened...`: show it as the failure a bank cares about. Count 1 or more with an `ERROR:` in the previous cell: the call failed; the answer is not grounded |
| 5 | 4. Skills - versioned procedure, not prompt text | `print("skills in project:")` | `list_skills` reads `client.skills.list()`; reads the skills attached to the served toolbox version | `skills attached to fsiws-nb35-fraud-toolbox` | Skills are resources at `skill://<name>`, not tools; they never appear in `tools/list` | `skills in project:` with one name per line (may include skills stuck in `Creating`, or other teams' skills), the attached list (empty when the storage prerequisite blocked creation), the resources note | A 403 or 409 from skills is the known storage prerequisite, not a Claude limitation |
| 6 | 5. Tool search - measure before you add it | `print("tools in this toolbox:", [getattr(t, "type", "?") for t in (version.tools or [])])` | Local only: prints tool types from the served version, then closes the client | The absence of tool search | A zero-match tool search ends the agent run; with one tool it earns nothing | `tools in this toolbox: [...]` (the search tool type), the `tool_search is deliberately absent...` line | None needed: local only |

## Room risks and fallback ladder

- If the default version lacks the dedicated Search index, stop before the model cell. Check the index binding and promotion in the facilitator's project.
- Connection identity without toolbox access gives `401 PermissionDenied` at tool enumeration, inside the run, not at create.
- Grounding can silently fail: read the output types and the summary's `ERROR:` line before the answer. `mcp_call` in the output types is present even when the call failed (`status=completed` with an `ERROR:` line); only a run with no error (`grounded.ok` true) and an answer that matches the retrieved results counts as grounded.
- All learners share `fsiws-nb35-grounded-fraud`; the helper reuses the matching version, but concurrent runs share Sonnet 5.5 RPM and ITPM.

Ladder: diagnose the failure -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (no grounded MCP call was observed today; only the tool definition and authentication pattern were shown).

## Questions for the room and evidence

- Why can a Claude Agent SDK process on a laptop use the same Foundry Toolbox?
- Which MCP auth field does this lab use, which is rejected outright, and why is a stored raw token worse than a project connection?
- What would change control need to see for a skill, and why does immutability matter?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Foundry Agent Service](../../10-foundry-agent-service.md). Probes: [skills create](../../probes/2026-12-15-skills-create.md) and [toolbox zero match](../../probes/2026-12-15-toolbox-zero-match.md). Related known issues in `config/known-issues.yaml`: `skill-create-returns-500`, `toolbox-tool-search-ends-run`, `version-create-does-not-promote` and `foundry-toolbox-approval-not-enforced`. No open check for notebook 35 is listed in the plan's "Open checks for the live run".

## Cleanup

Section 3 creates or reuses `fsiws-nb35-grounded-fraud`. The setup resources
persist in the project. See the [removal order and retained connection](../../delivery/cleanup.md#notebook-35-search-and-mcp).
Keep the executed copy and usage receipt private.

---
lab: 36
notebook: 09-foundry-agent-service/36-hosted-claude-agent.ipynb
mode: demo-then-hands-on
duration_min: 40
needs: [Claude Sonnet 5.5 deployment (role sonnet; both containers are deployed on it), two hosted agents fsiws-hosted-analyst and fsiws-hosted-agent-sdk deployed by the facilitator with scripts/deploy_hosted_agent.py, Foundry User (or Cognitive Services User) for each agent identity at the AI account scope, facilitator right to create role assignments on the AI account, Foundry project endpoint with a data-plane role to read and invoke agents, foundry and agent-sdk extras]
capacity: {rpm_per_learner: 10, itpm_per_learner: 40000, cold_start: true}
tasks: [HST-002]
zt: []
last_verified: null
by: claude
audience: facilitator
---

# Notebook 36: Hosted agents - bring your own Claude runtime

**Current source: live run pending (T24).** There is no live receipt on the Claude 5.5 deployments yet; T11's 2026-12-15 attempts never reached the model (host overload), and the offline build `--check` and `--lint` pass. Duration 40 minutes. Learners do not deploy: `DEPLOY_FROM_NOTEBOOK` is `False`, and the facilitator deploys both containers before the session. The capacity row is an estimate: each invocation runs a tool loop inside the container (the Messages API container allows up to 8 turns at `max_tokens=2048`; the Agent SDK container allows 12 turns and starts the Claude Code harness), and the notebook does not print per-turn usage.

## Before (T-15)

Well before T-15 (builds take minutes each), do this in three separate steps. (1) Deploy without the smoke test: `python scripts/deploy_hosted_agent.py --skip-smoke`. It builds, pins traffic and prints each agent's `identity: <principal id>` with the role it needs; it does not create any role assignment. (2) As the facilitator, assign each printed identity `Foundry User` (or `Cognitive Services User`) on the AI account behind the project endpoint, at account scope, and allow a few minutes for the assignment to propagate. (3) Run `python scripts/deploy_hosted_agent.py` again without the flag (an unchanged source creates no new version) and check that the smoke test prints `skill applied: YES` with no `SKILL TEXT LEAKED` line. Running the default command first on a new identity invokes the agent before it has the role, which typically ends in `INVOKE FAILED` with a bare 500.

Then run `python scripts/run_notebooks.py --match 36-hosted-claude-agent --timeout 300` once. Pass condition: the first cell prints `agent name : fsiws-hosted-analyst`, `source dir : src/hosted_agents/fsi-claude-hosted` and `sdk agent  : fsiws-hosted-agent-sdk`; the container cell lists `main.py`, `requirements.txt` and the two `skills/*/SKILL.md` files with sizes, the requirement lines and `zip payload: N bytes (service limit is 250 MB)`; the skills cell prints both skill names with descriptions and the three `~N tokens` lines; the deploy cell prints `Skipped. Run ...`; the version cell prints `versions:` with at least one active version and a `traffic:` rule (not `NONE - no version is being served.`); the identity cell prints `principal_id` and `client_id` and the role-assignment text; section 5 prints `Q: ...`, an answer and the elapsed seconds; section 6 prints `Skill applied: N/6 markers present.` with N of at least 4; section 7 prints a credit memo, `credit-memo markers: N/4 -> [...]` and `leaked surveillance format: no`; section 8 prints the bundled CLI size (or the skip line if the SDK is not installed) and `Hosted-agent availability` with versions for both agents; the last cell prints the Agent SDK answer, `skill markers: N/6` and `skill body leaked into reply: no`.

The T-15 run also warms both containers; a warm session bills CPU and memory until its idle timeout (default 15 minutes), so time it close to the session.

## Talk track (under two minutes)

Say: "A prompt agent is a record and Foundry owns the loop. A hosted agent is our container and we own the loop, the dependencies and an active-session compute bill. Both containers here call Claude with their own managed identity and load skills on demand: one writes the Messages API tool loop by hand, the other lets the Agent SDK own it. We check that a skill fired by its mandated output format, not by an HTTP 200."

Avoid saying: "hosted agents are a free upgrade" (they add a container to patch and an active-session meter), "Foundry Guardrails cover Claude" (they do not; the preview `rai_config` on a hosted agent is a separate layer, probed once), "the skill was used" before reading the marker lines, or "a 500 means the platform is down" (the two verified causes are a missing `aiohttp` and missing identity RBAC).

## Run sheet

| # | Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | If it fails |
|---|---|---|---|---|---|---|---|
| 0 | Before you start (first code cell) | `import json, os, sys, time` | Imports helpers from `src/fsi_workshop/foundry_agents.py`; `agent_name` adds the `fsiws-` prefix to both suffixes | The two container source folders | Same job, two implementations | `agent name : ...`, `source dir : ...`, `sdk agent  : ...` | Import error: install the `foundry` extra |
| 1 | 2. What is in the container | `for path in sorted(SOURCE.rglob("*")):` | Local only: lists the container files, prints `requirements.txt`, zips the folder with `zip_source` | The `aiohttp` pin in the requirement lines | There is no manifest in the zip; the deploy call is the manifest | One line per file with bytes, the requirement lines, `zip payload: N bytes ...` | None needed: local only |
| 2 | 3. Skills: progressive disclosure, made visible | `import re` | Local only: parses each `SKILL.md` front matter; estimates about 60 tokens of metadata per skill and body tokens as characters divided by 4 | `saved per request` | With 2 skills it is a rounding error; with 40 it decides viability | Both skill names with descriptions, then `metadata in every request`, `bodies if eagerly loaded`, `saved per request` as rough token estimates | None needed: local only |
| 3 | 4. Deploy | `# Set to True to deploy from the notebook. It is False by default because the` | With `DEPLOY_FROM_NOTEBOOK = False` nothing is called; if set to `True`, `deploy_hosted_agent` on role `sonnet`, 1 CPU, `2Gi`, `python_3_13`, then wait and pin traffic | The default `False` | A room of container builds is a poor use of a lab slot | `Skipped. Run python scripts/deploy_hosted_agent.py instead.` | Do not flip the flag in the room |
| 4 | Failure mode 2: version selection differs between resource types | `with project_client() as p:` | Reads the agent, its endpoint `version_selection_rules` and every version's status (an enum; read `.value`) | The `traffic:` line | A new hosted agent follows `@latest`; a toolbox does not promote | `versions:` with `N: active` lines, then `traffic:` with `version @latest -> 100%` or a pinned version | `ResourceNotFound` (404): the agent was not deployed; `NONE - no version is being served.`: pin with `activate_hosted_agent` |
| 5 | Failure mode 3: two causes of a bare 500 | `from fsi_workshop.foundry_agents import hosted_agent_identity` | Reads the latest version's `instance_identity` | `principal_id` | The identity exists; it has no model access until someone assigns a role at account scope | `container managed identity:` with `principal_id` and `client_id`, then the role-assignment and log-stream text | `IndexError`: no versions, so the agent was not deployed; on a projected screen, treat the ids as environment identifiers |
| 6 | 5. Invoke it | `question = "Review customer CUS-8890 for suspicious activity and give me your decision."` | `run_hosted_agent` uses `get_openai_client(agent_name=...)` and `responses.create`; inside the container, `AsyncAnthropicFoundry` with a token provider runs up to 8 `messages.create` turns at `max_tokens=2048` with the lookup and `load_skill` tools | The elapsed seconds | The first call after idle includes a cold start | `Q: ...`, the cold-start note, the answer, `[N.Ns]` | Bare `500`: missing `aiohttp` or identity RBAC (wrong account or project scope); `404`: wrong route or not deployed; time-out on a cold start: re-run once |
| 7 | 6. Did the skill actually fire? | `markers = ["CUSTOMER:", "BASELINE:", "REVIEWED:", "FINDINGS:", "DECISION:", "GAPS:"]` | Local only: checks the section 5 answer for the six surveillance-skill markers | The yes or NO column | A live container proves nothing about the skill; the format does | Six `yes`/`NO` lines, then `Skill applied: N/6 ...` or `Skill NOT applied: ...` | `Skill NOT applied`: say so; check the container logs for a `load_skill` call |
| 8 | 7. Ask something that should pick the *other* skill | `credit_q = ("CUS-4471 has applied for a working capital facility. "` | A second hosted invocation; local marker check for the credit-memo format and for leaked surveillance format | `leaked surveillance format` | Progressive disclosure only pays if routing is right | `Q: ...`, the credit memo, `credit-memo markers: N/4 -> [...]`, `leaked surveillance format: no` | `YES - routing problem`: show it as a finding, not a crash |
| 9 | 8. Claude Agent SDK bundled CLI discovery | `from importlib.metadata import version as _pkg_version` | Local only: measures the `_bundled/claude*` binary in the learner's own environment | The byte size | The wheel carries the harness; no Node, no npm | `claude-agent-sdk <version> ships its own CLI:`, one `_bundled/...` line with bytes, then the sample-corroboration lines | `claude-agent-sdk not installed ...`: install the `agent-sdk` extra or skip |
| 10 | Which container should a customer build? | `print("Hosted-agent availability in this project:\n")` | Lists versions and status for both hosted agents; a 404 is caught and reported | Both rows | Both containers are in the project; pick by who should own the loop | One line per agent with `versions N:active` or `not deployed (HTTP 404)` | A non-404 HTTP error is raised: check the project role |
| 11 | Same question, both containers | `sdk_q = "Review customer CUS-8890 for suspicious activity and give me your decision."` | If deployed, one invocation of the Agent SDK container (harness owns the loop: `skills="all"`, `setting_sources=["project"]`, two MCP lookups plus `Skill`, `max_turns=12`); local check for markers and for leaked skill-body text | `skill body leaked into reply` | 6/6 markers with a leaked body is the skill echoed, not applied | Up to 1,800 characters of answer, `skill markers: N/6`, `skill body leaked into reply: no`; or the not-deployed message | Not deployed: `python scripts/deploy_hosted_agent.py --agent sdk`; a bare 500: same two causes as section 5; a leak: failure mode 3, collect only assistant messages |

## Room risks and fallback ladder

- All learners invoke the same two containers on one Sonnet 5.5 deployment, and each invocation is a multi-turn loop; stagger sections 5, 7 and 9 by table. The Agent SDK container's first session also starts the harness cold.
- A bare `500` on invoke has two verified causes: `aiohttp` missing from the container, or the agent identity lacking a data-plane role at account scope (or on the wrong account when a resource group holds more than one). Fix at T-15, not in the room.
- Cold starts after idle can take long enough to look like a hang; the notebook says "Be patient".
- Container log streaming (`get_session_log_stream`) blocks; never run it in the same kernel as the invoke.
- Warm sessions bill CPU and memory until the idle timeout; the T-15 run and the session itself both start that meter.

Ladder: re-run after diagnosing -> recorded output (pending T24; use the facilitator's own T-15 run) -> demo-only -> skip the live call and tell the room what was not shown (no hosted invocation ran today; sections 2, 3 and 8 are local and still teach the boundary, the skill economics and the bundled CLI).

## Questions for the room and evidence

- What would make you choose a hosted agent over a prompt agent, given you now own the container and its bill?
- For a regulated review path, which container would you build, and why does "why did it call that tool" matter?
- How would you prove a skill was applied in production, rather than echoed or ignored?

Evidence: live run pending (T24); see [plan](../../probes/notebooks-01-36-plan.md). Concept narrative: [Foundry Agent Service](../../10-foundry-agent-service.md). The `rai_config` result quoted in the notebook comes from [the hosted RAI probe](../../probes/2026-12-15-hosted-rai-config.md). Related known issues in `config/known-issues.yaml`: `hosted-agent-needs-aiohttp-and-rbac`, `hosted-agent-rbac-account-scope`, `version-create-does-not-promote`, `agent-sdk-skills-dot-claude-path` and `agent-sdk-skill-body-leaks-into-reply`. No open check for notebook 36 is listed in the plan's "Open checks for the live run".

## Cleanup

No local files are written apart from the T-15 runner's executed copy under `.artifacts/executed/` (the zip in section 2 is built in memory). Azure resources: the notebook creates none with the default flag; the facilitator's deploy script creates hosted agents `fsiws-hosted-analyst` and `fsiws-hosted-agent-sdk` (a new version only when the source changes), and the facilitator separately created the role assignments for their identities (the script only prints the identity and the role it needs). Remove those role assignments by hand when you retire the agents. They are deliberately not deleted; idle sessions stop billing compute after the idle timeout. See the [inventory](../../delivery/cleanup.md) for the manual removal steps; note that it names the agents with an `fsi-` prefix, while the code uses `fsiws-`.

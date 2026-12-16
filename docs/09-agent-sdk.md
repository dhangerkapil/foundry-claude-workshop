# 09 - The Claude Agent SDK

**Lab:** [Notebooks 30-33 - Claude Agent SDK](../08-claude-agent-sdk/README.md)
**Read first:** [07 - Tool use](07-tool-use.md)

Everything up to here has been a request-response call. The Agent SDK is the point where Claude
gets a loop: it reads, plans, calls tools, observes results, and keeps going until the task is
done or something stops it.

This is the largest capability area in the workshop - **20 rows, all Native on both hosting
types** - and it is the strongest part of the Claude-on-Foundry story, because the SDK is a
client-side harness. It talks to a model endpoint; it does not depend on Anthropic's
infrastructure. Point it at Foundry and it works.

---

## Pointing it at Foundry

Set `CLAUDE_CODE_USE_FOUNDRY=1`. Claude Code detects an Azure-hosted deployment and adapts its
feature set automatically. Python and TypeScript only.

**Authentication needs no work at all.** When neither `ANTHROPIC_FOUNDRY_API_KEY` nor
`ANTHROPIC_FOUNDRY_AUTH_TOKEN` is set, it falls through to the Azure SDK default credential
chain. `/login` and `/logout` are disabled on Foundry, which is correct behaviour rather than a
limitation.

**Native Foundry mode: no token plumbing.** The bundled Claude Code CLI reads the same
`ANTHROPIC_FOUNDRY_RESOURCE` (or `ANTHROPIC_FOUNDRY_BASE_URL`) as the Messages API notebooks
and gets its own Entra tokens from the Azure credential chain, refreshing them as it goes. There
is no static token to mint and nothing expires an hour into a lab. The environment block,
which `fsi_workshop.auth.agent_sdk_env()` builds from `config/models.yaml`:

```bash
CLAUDE_CODE_USE_FOUNDRY=1
ANTHROPIC_FOUNDRY_RESOURCE=<your-foundry-resource>   # or ANTHROPIC_FOUNDRY_BASE_URL, never both
ANTHROPIC_DEFAULT_OPUS_MODEL=claude-opus-5-5         # the opus role's deployment
ANTHROPIC_DEFAULT_SONNET_MODEL=claude-sonnet-5-5     # the sonnet role's deployment
ANTHROPIC_DEFAULT_HAIKU_MODEL=claude-haiku-5-5       # the small role's deployment
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
# deliberately unset: ANTHROPIC_BASE_URL, ANTHROPIC_AUTH_TOKEN, ANTHROPIC_API_KEY,
# ANTHROPIC_FOUNDRY_API_KEY, ANTHROPIC_FOUNDRY_AUTH_TOKEN, ANTHROPIC_SMALL_FAST_MODEL
```

`ANTHROPIC_BASE_URL`, a static `ANTHROPIC_AUTH_TOKEN` or `ANTHROPIC_FOUNDRY_AUTH_TOKEN` and
`ANTHROPIC_SMALL_FAST_MODEL` belong to the older setup and override native mode when present
(the runtime reads `ANTHROPIC_FOUNDRY_AUTH_TOKEN` before it builds its refreshing credential);
`agent_sdk_env(set_process=True)` removes them, and the unused locator, from the Agent SDK
process.

**The native runtime cannot pin a tenant.** Its Azure CLI credential asks `az` for a token in
the CLI profile's *default* tenant and ignores `AZURE_TENANT_ID` (the Python clients pin it; the
native runtime has no option for it). If your CLI default is another tenant, the first agent
turn fails with `400 Token tenant ... does not match resource tenant`, so `agent_sdk_env()`
checks the profile first and stops with the remedy. Two fixes:

- `az login --tenant <AZURE_TENANT_ID>`, which makes that tenant your CLI default; or
- keep your everyday default and give the Agent SDK its own CLI profile:
  `AZURE_CONFIG_DIR=<folder> az login --tenant <AZURE_TENANT_ID>`, then set
  `WORKSHOP_AGENT_SDK_AZURE_CONFIG_DIR=<folder>`. `agent_sdk_env()` passes it to the Agent SDK
  process as `AZURE_CONFIG_DIR`.

A service principal or workload identity (`AZURE_CLIENT_SECRET`, a certificate or a federated
token) does honour `AZURE_TENANT_ID`, and managed identity in a hosted agent has a single
tenant, so neither needs this. Also keep `setting_sources` explicit: an `env` block in your own
`~/.claude/settings.json` is applied on top of this environment when user settings load, and
the lab helpers pass `setting_sources=[]` or `["project"]` for that reason.

**Model pinning is mandatory.** Set `ANTHROPIC_DEFAULT_OPUS_MODEL`,
`ANTHROPIC_DEFAULT_SONNET_MODEL` and `ANTHROPIC_DEFAULT_HAIKU_MODEL` to your actual deployment
names. Unpinned aliases resolve to model ids that may not be deployment names on your resource.

There is a cost-control reason too. **The harness sends background tasks to the Haiku tier.**
With `ANTHROPIC_DEFAULT_HAIKU_MODEL` pointing at a Haiku 5.5 deployment, that traffic is billed
at Haiku prices instead of competing with Opus for its 40 RPM ceiling. The reference
environment deploys Haiku 5.5 for this reason.

### One correction worth carrying

You do **not** need Node.js. The `claude-agent-sdk` wheel ships a self-contained binary at
`claude_agent_sdk/_bundled/claude` - about 239 MB of a 240 MB install. The npm PATH search in
the SDK's internals is only a fallback. Container logs from notebook 36 confirm the bundled binary is
what actually runs.

That matters twice: it removes a Node prerequisite from locked-down attendee laptops, and it
means the SDK install pulls roughly a quarter of a gigabyte. On venue wifi with twenty attendees,
that is worth pre-staging.

---

## Two entry points

**`query()`** - creates a new session per interaction and returns an async iterator of messages.
The right choice for bounded, one-shot tasks.

**`ClaudeSDKClient`** - maintains a session across exchanges, with streaming input,
`receive_response`, interrupts, `set_permission_mode`, `set_model` and MCP status operations.
Use it when the next action depends on what Claude just said.

Both accept a prompt as a string or an async iterable for streaming input.

---

## The controls that make it approvable

This is the part that matters for regulated workloads, and it is why the Agent SDK is a better story than "an
agent framework" in general. The controls are specific and inspectable.

**Permissions.** The permission system has a documented evaluation order: hooks, deny rules, ask
rules, permission mode, allow rules, then the `can_use_tool` callback.

One warning from Anthropic's own guide is worth repeating: **auto-approved tools never reach the
callback.** If you have a check that must run on *every* tool call - an audit log entry, a policy
evaluation - put it in a `PreToolUse` hook, not in `can_use_tool`. Otherwise it silently does not
run for the tools you allowed.

**Permission modes.** `default`, `dontAsk`, `acceptEdits`, `bypassPermissions`, `plan` and
`auto`. Plan mode is the interesting one for regulated work: Claude explores and plans freely,
but file edits and shell writes route to `can_use_tool` rather than auto-approving. That is the
"show me what you intend to do before you do it" shape a reviewer asks for.

Subagent inheritance has exceptions for `bypassPermissions`, `acceptEdits` and `auto`. Read
those before assuming a subagent is as constrained as its parent.

**Sandboxing boundaries.** `cwd`, `add_dirs` and `sandbox` bound tool access in the local
runtime, with path-rule anchoring. Two scope qualifications apply: additional directories grant not just file
access but **project configuration loading** from those paths; and this is a **local boundary,
not OS or container isolation**. Describing it as a sandbox to a security reviewer without that
qualification is overselling it.

**File checkpointing** (`enable_file_checkpointing`, off by default) is the "undo" story. It
persists and restores files, where sessions persist the conversation. `rewind_files(user_message_id)`
rolls back.

Its scope limit is worth teaching explicitly: **only changes made through the Write, Edit and
NotebookEdit tools are tracked.** Changes made through Bash commands are not captured, and
neither are subagent edits. An agent that shells out to move a file has made an unrecoverable
change.

**Cost controls.** `max_budget_usd` stops the run when the client-side cost estimate reaches a
threshold, and `ResultMessage` carries `usage` and `total_cost_usd`. Treat these as a **guard
rail, not billing truth** - Azure Cost Management remains authoritative for Foundry charges, and
the SDK's estimate is calculated against Anthropic's own pricing model.

**Setting sources - an inheritance risk.** When `setting_sources` is omitted or `None`, `query()` loads
the same filesystem settings as the Claude Code CLI: user, project and local. That means a
least-privilege lab can silently inherit the learner's entire personal configuration.

Worse, in **Python SDK 0.1.59 and earlier**, an empty list was treated the same as omitting the
option, so `setting_sources=[]` did **not** disable filesystem settings. A least-privilege
demonstration on an old pin is not least-privilege at all and gives no sign of it. Pin above
0.1.59 and assert the version.

---

## Composition

**Subagents** are separate agent instances for focused subtasks - context isolation,
parallelism, specialised instructions, restricted tools. Define them programmatically as
`AgentDefinition`, load markdown agents from `.claude/agents`, or use the built-in
general-purpose subagent.

**Filesystem skills** are `SKILL.md` files loaded from setting sources. The SDK reads metadata at
startup and loads full content only when a skill is invoked.

**These are not the Skills API.** The server-side Skills API is Missing on Azure hosting because
it runs in the code execution container ([Tool use](07-tool-use.md)). Filesystem skills are a
different mechanism entirely, they work fine on Foundry, and the facilitator deployment script
packages them inside the hosted Agent SDK container that notebook 36 invokes. Do not let the shared
word "skills" collapse two unrelated things.

**In-process MCP tools** via `@tool` and `create_sdk_mcp_server` run without a subprocess - lower
overhead, simpler deployment, easier debugging. **MCP server configuration** also supports local
stdio, remote HTTP/SSE and streamable HTTP. Prefer `allowed_tools` over broad
`bypassPermissions` for MCP access.

**Hooks** fire at `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `UserPromptSubmit`, `Stop`,
`SubagentStart`, `SubagentStop`, `PreCompact`, `PermissionRequest` and `Notification`. Some events
are **TypeScript-only**, so a Python lab must not promise full parity.

**Sessions** support `continue_conversation`, `resume`, `session_id`, `fork_session`,
`resume_session_at` and `resume_drops_turn`, plus local management via `list_sessions`,
`get_session_messages`, `get_session_info`, `rename_session` and `tag_session`.

**Plugins** load from local filesystem paths only and can package skills, agents, hooks and MCP
servers. The SDK **silently skips nonexistent paths**, so assert plugin presence from the system
init message rather than assuming your plugin loaded.

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**20 tracked capabilities in this area.**

On Hosted on Azure: 20 native.

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `agent-sdk-cost-usage-reporting` | Native | Native | core<br>(taught in the main path) | ResultMessage usage and total_cost_usd; max_budget_usd client-side estimate |
| `agent-sdk-file-checkpointing` | Native | Native | core<br>(taught in the main path) | enable_file_checkpointing; rewind_files(user_message_id) |
| `agent-sdk-filesystem-skills` | Native | Native | core<br>(taught in the main path) | SKILL.md files from user/project/add_dirs; controlled by skills option |
| `agent-sdk-hooks` | Native | Native | core<br>(taught in the main path) | Python supports core hook events; TypeScript has additional lifecycle hooks |
| `agent-sdk-in-process-mcp-tools` | Native | Native | core<br>(taught in the main path) | @tool plus create_sdk_mcp_server; no subprocess required |
| `agent-sdk-mcp-server-configuration` | Native | Native | core<br>(taught in the main path) | stdio, SSE, streamable HTTP and in-process SDK MCP servers |
| `agent-sdk-permission-modes` | Native | Native | core<br>(taught in the main path) | default, dontAsk, acceptEdits, bypassPermissions, plan and auto |
| `agent-sdk-permissions` | Native | Native | core<br>(taught in the main path) | hooks, deny rules, ask rules, permission mode, allow rules, can_use_tool |
| `agent-sdk-plugins` | Native | Native | extension<br>(self-paced extension) | local plugin paths only; package skills, agents, hooks and MCP servers |
| `agent-sdk-query-entry-point` | Native | Native | core<br>(taught in the main path) | query(prompt=..., options=...); async iterator; one-shot by default |
| `agent-sdk-sandboxing-boundaries` | Native | Native | core<br>(taught in the main path) | cwd, add_dirs and sandbox settings bound tool access in the local runtime |
| `agent-sdk-session-resume-fork` | Native | Native | core<br>(taught in the main path) | continue_conversation, resume, session_id, fork_session, resume_session_at |
| `agent-sdk-setting-sources` | Native | Native | core<br>(taught in the main path) | omitted loads user, project and local; version-sensitive empty-list behaviour |
| `agent-sdk-slash-commands` | Native | Native | demo<br>(shown, not run by learners) | dispatch /commands in prompts; init message lists slash_commands |
| `agent-sdk-streaming-client` | Native | Native | core<br>(taught in the main path) | ClaudeSDKClient; multi-turn streaming session with interrupts and dynamic controls |
| `agent-sdk-streaming-input` | Native | Native | demo<br>(shown, not run by learners) | prompt may be str or AsyncIterable[dict] |
| `agent-sdk-subagents` | Native | Native | core<br>(taught in the main path) | programmatic AgentDefinition, filesystem agents and built-in general-purpose |
| `agent-sdk-system-prompt-output-style` | Native | Native | core<br>(taught in the main path) | system_prompt string, preset or file; output_format for structured responses |
| `agent-sdk-todo-tracking` | Native | Native | demo<br>(shown, not run by learners) | task-tracking tools opt in through allowed_tools; task budget available |
| `claude-agent-sdk-on-foundry` | Native | Native | core<br>(taught in the main path) | Native Entra route: CLAUDE_CODE_USE_FOUNDRY=1, ANTHROPIC_FOUNDRY_RESOURCE and explicit ANTHROPIC_DEFAULT_*_MODEL pins; no static-token recipe. |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Industry application

The scenario in notebooks 30-33 is **credit-memo review**. A credit memo is a multi-document analytical task: financial
statements, covenant schedules, the relationship manager's narrative, prior-year comparisons. It
genuinely needs a loop, because the next thing to look at depends on what the last thing said.

It is also a task where an unbounded agent is unacceptable. The lab's constraints are the lesson:

- A **bounded working directory** - the agent sees this deal file and nothing else on the
  analyst's machine.
- **Explicit tool permissions** rather than `bypassPermissions`.
- A **`PreToolUse` hook** that logs every tool call, positioned there deliberately because
  auto-approved tools never reach `can_use_tool`.
- **Plan mode** so the agent's intent is reviewable before anything is written.
- A **budget cap**, because an agent in a loop is an agent that can spend.

The deliverable is a **least-privilege agent with a bounded working directory** - and, more
usefully, the argument for why each constraint is there. That argument is what gets an agentic
PoC past a risk function.

Permissions and hooks, sessions and memory, and subagents and skills are all **shipped** - they
are notebooks 32 and 33. The lab catalog still carries separate `designed` entries for them
(modules 12, 14, 16 and 17) because the material is folded into these four consolidated
notebooks rather than existing as standalone labs; that is what the `covered_here` field on the
Claude Agent SDK entry records. See [the lab catalog](../config/lab-catalog.yaml). Nothing in
this deep dive is unbuilt.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Claude Agent SDK** - 125 min, 4 notebook(s). Example scenario: KYC and fraud case review.

| Notebook | What it covers |
| --- | --- |
| [`30-agent-sdk-on-foundry.ipynb`](../08-claude-agent-sdk/30-agent-sdk-on-foundry.ipynb) | Claude Agent SDK on Microsoft Foundry |
| [`31-custom-tools-and-mcp.ipynb`](../08-claude-agent-sdk/31-custom-tools-and-mcp.ipynb) | Streaming client and in-process MCP tools |
| [`32-permissions-and-hooks.ipynb`](../08-claude-agent-sdk/32-permissions-and-hooks.ipynb) | Permissions, hooks and sandbox boundaries |
| [`33-sessions-and-subagents.ipynb`](../08-claude-agent-sdk/33-sessions-and-subagents.ipynb) | Sessions, plugins and subagents |

**Total: 4 notebook(s), about 125 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Prerequisites and cost ceiling

**Prerequisites**

- 00-setup and 01 complete: `.venv` created, Entra login working, config resolving.
- **The `agent-sdk` extra installed**: the complete workshop command is `uv sync --locked --python 3.13 --all-extras`.
  This is the one prerequisite no other track has, and it is a large download -
  the wheel carries a bundled `claude` binary of about 239 MB. The reference run
  used `claude_agent_sdk` **0.2.144**. A separate `npm install -g
  @anthropic-ai/claude-code` is *not* required; the SDK looks for its bundled
  binary first and only falls back to a PATH lookup.
- `fsi-workshop preflight` reporting green (equivalently
  `./scripts/workshop.sh preflight`, or `python -m fsi_workshop.cli preflight`).
  Preflight reports the Claude Code CLI
  as SKIP when it is absent, which is expected and not a blocker for this track.

**Cost ceiling.** Read §4.1 before you set a budget. Naive arithmetic
overestimates this track by roughly an order of magnitude.

### 4.1 The cost profile is cold-versus-warm, not per-call

Measured on the earlier `claude-opus-5` deployment (2026-08-30) and read out of `.artifacts/executed/`. The token pattern carries over to the 5.5 line-up; re-price with Opus 5.5 at $4/$20 per million (the T24 live-run table (pending) is tracked in [`probes/notebooks-01-36-plan.md`](probes/notebooks-01-36-plan.md)):

| Run | Uncached input | Cache write | Cache read | Output | Cost |
|-----|---------------:|------------:|-----------:|-------:|-----:|
| Messages API, one question (notebooks 02-05) | ~300 | 0 | 0 | ~100 | ~$0.001 |
| Notebook 30, **cold** session | 2 | 17,742 | 0 | 58 | **$0.1123** |
| Notebook 30, **warm**, same directory | 2 | 0 | 17,742 | 47 | **$0.0101** |
| Notebook 31, tools + MCP, streaming | 6 | 3,324 | 51,001 | 214 | $0.0517 |
| Notebook 32, permissions and hooks | 4 | 1,591 | 1,142 | 238 | $0.0165 |
| Notebook 33, sessions and subagents | 2 | 1,027 | 15,184 | 45 | $0.0151 |

**The cold start is a cache write, and it is paid once.** The harness ships a
large system prompt and tool schema on the first session in a working directory.
The next session reads the same harness back at cache-read rates - about **11x
cheaper** on the same deployment.

Three operational caveats:

- **Historical harness measurement (2026-08-30).** The probe on `claude-sonnet-5`
  measured 2,452 + 29,877 rather than 2 + 17,742. It varies with SDK
  configuration. Treat any cold figure as an order of magnitude.
- **Historical price comparison (2026-08-30).** The Opus cold start cost more
  while sending fewer tokens because Opus 5 was $5/$25 per million against
  Sonnet's $2/$10.
- On the 5.5 line-up, Opus 5.5 is $4/$20 and every model has the same default
  40,000 ITPM, so pick the model
  for quality and price, not for quota headroom. Every invocation still consumes RPM,
  and generated tokens count toward OTPM.
- **The cache is short.** Every measured run reported
  `ephemeral_5m_input_tokens`; none reported `ephemeral_1h`. **A coffee break
  makes the room cold again.** Budget a cold start per learner per *segment*,
  not per day.

Budget the track as *one cold start plus N warm calls per learner*, not N times
any single figure. Twelve learners at one cold start and five warm calls each is
**$1.95**. Costing all six calls as cold starts gives $8.09 - four times too
high, which is how an Agent SDK segment gets cut from an agenda it could
comfortably afford.

**NOT VERIFIED:** whether one learner's cache write warms another learner's
session. All measurements were a single identity in a single working directory.
Do not plan capacity assuming the room shares a cache.

### Data classification

| Item | Classification | Handling |
|------|---------------|----------|
| `data/synthetic/fraud_alerts.jsonl` (30 alerts) | Synthetic, non-sensitive | Safe to display and screen-share |
| KYC risk signals in notebook 32 | Synthetic | Safe to display |
| Entra access token | **Secret** | Never printed. In native Foundry mode the CLI acquires it itself; no notebook handles it |
| `.artifacts/agent-sdk-sandbox/` | Scratch | Deleted by `fsi-workshop cleanup` |

The agent is given `add_dirs` access to `data/synthetic/` **and nothing else**.
That is deliberate and it is the demonstration - see the permissions and sandbox walkthrough in
notebook 32.

### Minimum live path and safe stop point

**Minimum live path:** notebook 30 alone. It proves the SDK reaches Foundry and
produces the cost table that the rest of the track depends on.

**Safe stop point:** end of notebook 31. Notebooks 30 and 31 tell a complete story -
an agent runs against the bank's own resource, and it can be given bank data
safely. Notebooks 32 and 33 deepen governance and session handling but nothing
later depends on them.

If you are short on time, cut notebook 33 before notebook 32. The governance
content in notebook 32 is what a bank audience asks about.

### Knowledge check

1. Why does the Agent SDK need no token in its environment, while a static
   `ANTHROPIC_AUTH_TOKEN` would break a long session?
2. A learner's second Agent SDK cell costs a fraction of their first. What
   changed, and what would make it expensive again?
3. What does `can_use_tool` guarantee, and what does it not guarantee?
4. Why is an in-process MCP tool easier to get through a bank's review than a
   subprocess MCP server?
5. `setting_sources=[]` and `setting_sources=['project']` differ how, and why
   does it matter in a shared workshop?

### Stretch challenge

Give the fraud-reviewer subagent in notebook 33 a real handoff: have the main
agent summarise an alert, hand it to the read-only subagent for a second
opinion, and reconcile the two answers. The reference run *constructs* the
`AgentDefinition` but does not execute the handoff, to control spend - so this
is genuinely unrun ground, and it will cost more than the other cells.

### Accessibility notes

Streaming output in notebook 31 arrives incrementally and can be hard to follow
on a screen reader. Every streamed cell also prints a single consolidated
`answer:` line at the end - read that instead. Every diagram in the notebooks is
described in prose immediately below it.

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with
source URLs and verification dates. See
[the compatibility matrix](compatibility.md).

**Next:** [10 - Foundry Agent Service](10-foundry-agent-service.md)

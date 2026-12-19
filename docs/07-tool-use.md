# 07 - Tool use

**Lab:** [Notebooks 22-25 - Tool use](../06-tool-use/README.md)
**Pillar:** [Tools, MCP and skills](../11-tools-mcp-and-skills/README.md)
**Read first:** [02 - The Messages API](02-messages-api.md)

Tool use is where a Claude application stops being a text generator and starts being something a
risk function has an opinion about. It is also the area with the widest gap between the two
hosting types, because **the division that matters is not "which tools exist" but "who runs
them"**.

---

## Client tools versus server tools

This one distinction explains most of the Foundry gap in this area.

**Client tools** - Claude returns a `tool_use` block, **your application executes it**, and you
return a `tool_result`. Claude never runs anything. The custom tools you define, plus bash, text
editor and memory, all work this way.

Client tools work fine on Foundry, because nothing has to run on Anthropic's infrastructure. The
safety boundary is entirely yours - which is more work and, for regulated workflows, usually what you want
anyway.

**Server tools** - Anthropic runs the tool inside their own container as part of serving the
request. Code execution, programmatic tool calling and the Skills API all work this way.

**Foundry does not run Anthropic's server-side container.** That is a single architectural fact,
and it predicts four separate "missing" rows:

| Capability | Hosted on Azure | Why |
| --- | --- | --- |
| `code-execution` | Missing - 400 by design | Needs the server container |
| `programmatic-tool-calling` | Missing - 400 by design | Needs the server container |
| `agent-skills-api` | Missing | Skills delivered via the Skills API **run inside the code execution container** |
| `files-api` | Missing - 400 by design | Same infrastructure boundary |

Once you know that, you can predict the answer for a feature you have not looked up yet, which is
more useful than memorising four rows.

### Keep the two Skills APIs separate

The historical `skill-create-returns-500` receipt concerned Foundry project skill
creation. It does not establish support for Anthropic's server-side Skills API.
The current `azure-ai-projects` 2.12 GA path is `project.skills.create`; the
[dated SDK probe](probes/foundry-sdk-2-12.md) returned a specific package-storage
403 on both inline and ZIP uploads in the reference project. Registration remained
in Creating with no readable version. This is an unmet project prerequisite, not
evidence that a usable procedure reached Claude.

**Do not confuse this with Agent SDK filesystem skills.** Those are a completely different
mechanism - `SKILL.md` files loaded from the filesystem by the SDK - they are unaffected, they
remain a separate teachable path on Foundry. See
[The Claude Agent SDK](09-agent-sdk.md).

### Versioned Foundry toolboxes and skills

Reviewers accepted notebook 38 on 17 December 2026. It stages immutable
toolbox versions, promotes a default with `toolboxes.update(default_version=...)`
and connects a local Claude client through an exact version URL. The Foundry
code interpreter receives only a bounded Meridian snapshot and fixed code.
Anthropic's server-side code execution remains unavailable on Hosted on Azure.

Tool search can return an MCP semantic error inside HTTP 200. Check the tool result
before accepting a narrative. Toolbox `require_approval` metadata describes what a
consumer should enforce; notebook 38's trusted client grant is the actual boundary.
A denied call must never reach the MCP endpoint.

Notebook 39 pins credit-memo and SAR procedure versions in a separate
[basic project](delivery/skills-prerequisites.md) and reads them as MCP skill resources. The client supplies refreshing Entra credentials through the shared
credential helper. Skill text is untrusted instruction content: it cannot acquire
script access, change the system role or widen an approved tool set. The workshop
requires a real load of both selected versions before accepting the drafts.

Notebook 40 implements a read-only D02 MCP service following the FastMCP pattern
with MCP 2.2's renamed `MCPServer` API. It checks raw arguments before coercion,
limits postings to 20, projects only necessary fields, and audits denied writes as
well as reads. A host-selected fixture is checked on every call. Local OS process
ownership supplies its identity boundary; it is not a demonstration of remote
banking-user authentication or a human approval service.

See the [live/local evidence and limitations](probes/tools-mcp-skills.md) before
delivery. Stop at each notebook's labelled minimum path if a prerequisite is
missing; do not describe that stop as a complete live run.

---

## What works well

**Custom client tools** are the backbone of the lab and of most tool-using applications. Define a JSON schema,
Claude decides when to call it, you execute it.

**Parallel tool use** is on by default: Claude may emit several `tool_use` blocks in one
assistant turn. You choose whether to run them concurrently or in sequence, but you must return
**one `tool_result` per `tool_use`, together, in the next user message**.

The operational warning here is ordering. Claude requesting three tools in one turn does not mean they
are safe to run in parallel. If two of them have side effects, the ordering risk is yours to
manage, because the API expresses no dependency between them.

**`tool_choice`** controls whether Claude may use tools (`auto`), must use one (`any`), must not
(`none`), or must use a specific named tool. It is a **control surface, not a sandbox** - it
shapes what Claude asks for, not what your code is willing to do. Never treat `tool_choice` as an
authorisation mechanism.

**`strict: true`** validates tool names and inputs against the schema. See
[Structured outputs](04-structured-outputs.md). Not accepted on `mcp_toolset` or the computer and
browser toolsets.

**Bash and text editor tools** are both client tools with no beta header - Claude asks, you
execute. Two practical notes: the bash tool is **bash-shaped, not PowerShell-shaped**, so wrap it
carefully on Windows; and the text editor tool (`str_replace_based_edit_tool`) fails on
inexact matches, which is a teachable behaviour rather than a bug.

**Tool search** is fully supported on Azure hosting: both
`tool_search_tool_bm25_20251119` and `tool_search_tool_regex_20251119`, plus the legacy aliases.
BM25 and regex are **variants, not versions** - neither supersedes the other, so pick by
retrieval behaviour, not by recency.
Mark rarely used tools with `defer_loading: true` and only the definitions a search matches
are loaded into context. Notebook 22 makes one live tool-search call so you can see the
`server_tool_use` search block before the client `tool_use`. This is the Messages API tool; the
Foundry toolbox `tool_search` (notebooks 35 and 38) is a different, MCP-level search with its own
zero-match caveat.

**Asynchronous tools** let a slow client-side call return later instead of blocking the turn.
They are documented for both hosting types; the request shape was not probed for this release,
so notebook 25 keeps the synchronous loop and teaches the same error rules.

**The memory tool** (`memory_20250818`) is client-side: Claude requests file operations under
`/memories` and your application executes them. Treat every write as a state change - validate
paths, keep personal data out and log it - the same rule notebook 24 applies to card actions.

---

## Web access: partial, and one source contradicts itself

**Web search** works on Azure hosting but only version `web_search_20250305`. No dynamic
filtering, no response inclusion, no cache bypass. It is billed **$10 per 1,000 searches on top of
tokens**, which is easy to overlook in a cost model.

(A `web_search_20260318` version string is reported in various places. It appears on none of the
nine Learn pages checked. Pin the version explicitly in configuration.)

**Web fetch** is marked `conflict`, and the conflict is unusually clear: **the same Learn table
cell** says web fetch "requires a Hosted on Anthropic infrastructure deployment" and then says
"For Hosted on Azure deployments, only the `web_fetch_20250910` tool version is supported."
That is a contradiction within a single cell, not a disagreement between two pages.

The workshop does not resolve it and does not build a live dependency on it. Probe your own
deployment.

Because both are unreliable as a live dependency in a workshop setting - network egress,
rate limits, non-deterministic results - notebooks 22-25 ship a **deterministic fallback dataset** so the
exercise works regardless.

---

## MCP

The **MCP connector on the Messages API** lets Claude reach remote HTTP and SSE MCP servers.
Listed as `azureAiBeta` in the feature matrix - beta header `mcp-client-2025-11-20`. The older
`mcp-client-2025-04-04` is deprecated.

Note "remote HTTP/SSE servers only" - this path does not spawn local stdio servers. If you want
local or in-process MCP, that is the Agent SDK's job, and it works differently. See
[The Claude Agent SDK](09-agent-sdk.md) and [Foundry Agent Service](10-foundry-agent-service.md)
for the Toolbox-over-MCP route.

---

## Deliberately excluded

- **Computer use and browser use toolsets** - explicitly unsupported for Claude on Foundry
  regardless of hosting type. Legacy beta computer-use versions still exist, but the current
  `computer_toolset_20260801` and `browser_toolset_20260801` do not. A good teaching moment about
  hosting trade-offs; not a lab.
- **Advisor tool** - listed among features not supported on Foundry. Customers ask; answer with
  the citation.
- **Claude managed agents** - a separate Anthropic hosted-agent product, distinct from the Claude
  Agent SDK, and frequently confused with it. Explained, not built.

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**22 tracked capabilities in this area.**

On Hosted on Azure: 8 native, 4 partial, 1 preview, 3 custom work, 6 missing.

7 of these behave differently depending on hosting type: `agent-skills-api`, `code-execution`, `foundry-skills-over-mcp`, `foundry-toolbox-tool-search`, `programmatic-tool-calling`, `web-fetch`, `web-search`. If your design depends on one of them, confirm your hosting type first - see [Models and hosting](01-models-and-hosting.md).

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `advisor-tool` | Missing | Missing | excluded<br>(deliberately out of scope) | not supported on Foundry |
| `agent-skills-api` | Missing | Preview | extension<br>(self-paced extension) | Anthropic Agent Skills API is Anthropic-hosted only on Foundry. It is separate from Foundry platform tools and filesystem skills. The list endpoint is reachable. Creation and runtime support are separate checks. |
| `azure-connector-namespace` | Custom work | Custom work | extension<br>(self-paced extension) | Connector Namespace GA; BYO images preview. Claude MCP client wiring is inferred, not validated. |
| `bash-tool` | Native | Native | extension<br>(self-paced extension) | bash_20250124; client executes a persistent shell session |
| `claude-async-tools` | Native | Native | core<br>(taught in the main path) | Client-managed asynchronous tools; version-specific shape must be checked before notebook refresh. |
| `claude-client-computer-use` | Native | Native | excluded<br>(deliberately out of scope) | Anthropic client-executed computer-use tool on 5.x; distinct from Foundry computer use and newer unavailable toolset bundles. |
| `claude-managed-agents` | Missing | Missing | excluded<br>(deliberately out of scope) | separate Anthropic hosted-agent product |
| `code-execution` | Missing | Native | extension<br>(self-paced extension) | Anthropic server-side code execution is Anthropic-hosted only on Foundry. It is separate from Foundry platform tools and filesystem skills. |
| `computer-use-and-browser-use-toolsets` | Missing | Missing | excluded<br>(deliberately out of scope) | computer_toolset_20260801 and browser_toolset_20260801 unavailable; legacy beta computer-use versions remain |
| `foundry-skills-over-mcp` | Partial | Conflicting sources | core<br>(taught in the main path) | **Azure:** A basic project served both pinned procedures over MCP. The credit draft failed the review label check. **Anthropic:** SDK 2.12 exposes GA Skills CRUD while Learn labels the feature preview. This hosting path remains untested. |
| `foundry-toolbox-tool-search` | Partial | Not documented | core<br>(taught in the main path) | **Azure:** A Claude prompt agent searches and calls toolbox tools (probed 2026-12-15), but a zero-match tool_search ends the whole agent run with tool_user_error; a GPT agent fails the same way. Notebook 38 passed on 2026-12-17 using the signed interpreter result. **Anthropic:** Not probed; no Anthropic-hosted Claude 5.5 deployment on the validation resource. |
| `mcp-connector-messages-api` | Preview | Preview | extension<br>(self-paced extension) | beta header mcp-client-2025-11-20; remote HTTP/SSE servers only |
| `parallel-tool-use` | Native | Native | core<br>(taught in the main path) | multiple tool_use blocks in one assistant turn; application chooses execution order |
| `partner-managed-mcp` | Custom work | Custom work | extension<br>(self-paced extension) | Snowflake, MongoDB, Databricks Genie, Cosmos DB and Oracle managed MCP; mixed GA/preview and service-specific entitlements. |
| `programmatic-tool-calling` | Missing | Native | extension<br>(self-paced extension) | programmatic tool calling is Anthropic-hosted only on Foundry. It is separate from Foundry platform tools and filesystem skills. |
| `read-only-banking-mcp` | Custom work | Custom work | core<br>(taught in the main path) | Local MCP application pattern with a trusted startup grant enforced per call; OS process identity, not remote banking-user authentication. |
| `text-editor-tool` | Native | Native | extension<br>(self-paced extension) | text_editor_20250728; client executes view/create/str_replace/insert; verify the selected 5.5 deployment |
| `tool-choice-control` | Native | Native | core<br>(taught in the main path) | tool_choice controls auto, any, none or a named tool where supported |
| `tool-search` | Native | Native | extension<br>(self-paced extension) | **Azure:** tool_search_tool_bm25_20251119 and tool_search_tool_regex_20251119, plus legacy aliases |
| `tool-use-client-side` | Native | Native | core<br>(taught in the main path) | custom tools plus bash, text editor, memory |
| `web-fetch` | Partial | Native | gated<br>(has a prerequisite or caveat) | **Azure:** web_fetch_20250910 only (probed); the 2026 versions with dynamic filtering, response inclusion or cache bypass return 400 |
| `web-search` | Partial | Native | extension<br>(self-paced extension) | **Azure:** web_search_20250305 only; no dynamic filtering, response inclusion or cache bypass |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Industry application

The scenario in notebooks 22-25 is **card-fraud alert triage**, and the design constraint is the interesting part.

An analyst working a fraud queue needs the model to gather evidence: pull the transaction, fetch
the cardholder's recent pattern, check the merchant, look up the device. Those are read-only
tools, and Claude can call several in one turn - a natural fit for parallel tool use.

Then it needs to **act**: block the card, raise a case, contact the customer. Those are not
read-only, and no bank will let a model do them unattended.

So the lab builds **a read-only tool loop with an explicit approval boundary before any action**.
Claude gathers freely and proposes an action; a human approves; only then does the write tool
run. That shape - broad read, gated write - is the pattern that makes agentic work
approvable, and it is worth more than any individual tool.

The deliverable is that loop, working, with the approval gate demonstrably in the path.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Tool use** - 105 min, 4 notebook(s). Example scenario: Card-fraud alert triage.

| Notebook | What it covers |
| --- | --- |
| [`22-client-tools.ipynb`](../06-tool-use/22-client-tools.ipynb) | Client-side tools for card-fraud alert triage |
| [`23-parallel-and-tool-choice.ipynb`](../06-tool-use/23-parallel-and-tool-choice.ipynb) | Parallel tool use and tool choice for fraud triage |
| [`24-approval-before-action.ipynb`](../06-tool-use/24-approval-before-action.ipynb) | Approval before action for fraud tools |
| [`25-tool-errors-and-limits.ipynb`](../06-tool-use/25-tool-errors-and-limits.ipynb) | Tool errors and turn ceilings |

**Foundry Toolbox for Claude** - 45 min, 1 notebook(s). Example scenario: S16/S05: Payment exceptions and card-fraud triage.

| Notebook | What it covers |
| --- | --- |
| [`38-foundry-toolbox-for-claude.ipynb`](../11-tools-mcp-and-skills/38-foundry-toolbox-for-claude.ipynb) | Foundry Toolbox for Claude |

**Foundry Skills served to Claude over MCP** - 45 min, 1 notebook(s). Example scenario: S04/S06: Credit memo and SAR narrative drafting.

| Notebook | What it covers |
| --- | --- |
| [`39-foundry-skills-over-mcp.ipynb`](../11-tools-mcp-and-skills/39-foundry-skills-over-mcp.ipynb) | Foundry Skills served to Claude over MCP |

**Read-only core-banking MCP with an approval policy** - 60 min, 1 notebook(s). Example scenario: S16: Payment disputes and treasury investigations.

| Notebook | What it covers |
| --- | --- |
| [`40-read-only-banking-mcp.ipynb`](../11-tools-mcp-and-skills/40-read-only-banking-mcp.ipynb) | Read-only banking MCP with an approval policy |

Also mapped to this area but not built: module 15.

**Total: 7 notebook(s), about 255 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Prerequisites and cost ceiling

Complete [setup](../00-setup/README.md) and the Messages API labs before running
tool calls. Use the current role configuration and the per-notebook limits in
the run sheet; the historical measurements below are reference evidence.

Reviewers accepted notebooks 22 to 25 on 16 and 17 December 2026. See the
[validation report](../WORKSHOP-VALIDATION-REPORT.md#results-by-notebook) for the Haiku 5.5 results.

#### Historical validation of notebooks 22-25 (2026-08-30, earlier line-up)

The following model, quota and cost figures describe the August validation of
notebooks 22-25. They are retained as historical evidence, not the current
deployment inventory or the delivery budget for notebooks 38-40. Use preflight
and your local model configuration to check today's available deployments.

| Item | Value |
| --- | --- |
| Model role in that run | `small`, resolved to `claude-sonnet-5` |
| Deployments in that run | `claude-sonnet-5` at 20 RPM / 20,000 ITPM, `claude-opus-5` at 40 RPM / 40,000 ITPM; OTPM is separate |
| Haiku in that run | No Haiku deployment was available for that validation |
| Per-notebook ceiling | `BudgetGuard(max_usd=0.08)` in each live notebook |
| Measured cost, all four notebooks | approximately $0.0438 |
| Measured requests | 12 live model requests |
| Measured tokens | 10,770 input tokens and 2,233 output tokens |
| Measured live execution time | 65.9 seconds across the main execution cells |

Measured on 2026-08-30 against the reference Foundry resource: notebook 22 $0.0095, notebook 23 $0.0094, notebook 24 $0.0165 and notebook 25 $0.0084. The local turn-ceiling demonstration in notebook 25 made 0 requests and cost $0.0000.

Pricing checked on 2026-08-30 at platform.claude.com: Opus 5 is listed at $5 input / $25 output per million tokens, and Sonnet 5 at $2 input / $10 output per million tokens. Microsoft documents that Foundry converts usage from those published per-model rates before CCU billing; private-offer discounts, currency conversion and tax are customer-specific.

### Data classification

Synthetic throughout. The fraud alerts include card-shaped and customer-shaped fields, but they are workshop data. Do not replace them with real cardholder, PAN, transaction or fraud-case data in a shared workshop resource.

Treat the tool boundary as if the data were sensitive anyway. The lab is deliberately written this way because developers learn their logging, approval and error-handling habits on samples before they touch real systems.

### Minimum live path and safe stop point

If time is short, run notebooks 23 and 24. Notebook 23 teaches the surprising endpoint behaviour around specific `tool_choice`; notebook 24 teaches the approval control boundary.

Safe stop point is after notebook 24. Notebook 25 is valuable, but it can be assigned as take-home work if the group has already understood that all tool errors and loop ceilings are application responsibilities.

If Sonnet quota is exhausted, stop and check the current model configuration and
delivery budget before choosing a fallback. The historical Opus quota above does
not establish current capacity; the shared deployment also serves other work.

### Current tools, MCP and skills labs

Notebooks 38 and 39 select the configured `sonnet` role. On 17 December 2026,
the interpreter in 38 matched the independent calculation of 10,968,202 cents.
On 18 December, notebook 39 passed the upload and toolbox checks. Separate
MCP reads matched both procedures. The credit draft reached the 600-token
limit without the required review label. Execution stopped before SAR drafting.
The two credit responses cost an estimated USD 0.016134.
Their USD 0.50 and USD 0.25 planning allowances are not measured billing ceilings.
Notebook 38 also incurs a separate sandbox session charge.

Reviewers accepted notebook 40 on 17 December 2026. Haiku 5.5 used 565 input
and 310 output tokens, an estimated USD 0.0002115 against the USD 0.01
allowance. The [earlier draft](probes/tools-mcp-skills.md) needed a factual
correction. Check each financial claim against the source records. See the
[facilitator run sheets](../11-tools-mcp-and-skills/README.md#cost-evidence-and-cleanup)
for the exact model, status, safe stop and unmeasured service charges.

### Knowledge check

1. Where does a client tool execute: in the model, in Microsoft Foundry, or in your application process?
2. In the reference run, what happened when `tool_choice` specified `get_alert`?
3. Why is `request_card_block` safer than a direct `block_card` tool?
4. What field marks a tool result as an error that the model should handle differently?
5. Why does a max-turn ceiling belong in even a read-only tool loop?

Answer to 2: the endpoint returned `get_alert`, `get_cardholder` and `get_transaction`. Specific tool choice forced `get_alert` to appear; it did not make `get_alert` exclusive.

### Stretch challenge

Add a synthetic `request_limit_increase` approval tool that always requires a second identity and carries a deterministic idempotency key. Then add one forced diagnostic case where the client receives an approval request for a card ID not present in the fraud-alert dataset. The expected behaviour is not to improvise a limit change; it is to return a clear approval rejection reason and preserve an audit event.

REJECTED: adding a real card-processor call, because this workshop is a PoC over synthetic data and should not create or modify customer-impacting records.

### Accessibility notes

- Every important result is printed as text: `tool_use`, `tool_result`, `APPROVAL_REQUIRED`, `PASS`, `is_error` and `stop_reason`.
- The parallel-tool result is a count and a list of tool names, not a colour-coded diagram.
- The approval audit trail is chronological text and can be read aloud.
- When presenting, say the tool names and `stop_reason` values aloud. Do not say "the highlighted cell".

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with
source URLs and verification dates. See
[the compatibility matrix](compatibility.md).

**Next:** [08 - Safety and evaluation](08-safety-and-evaluation.md)

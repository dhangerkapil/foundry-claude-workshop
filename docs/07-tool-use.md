# 07 - Tool use

**Lab:** [Notebooks 22-25 - Tool use](../06-tool-use/README.md)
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

### Diagnosing a misleading service response

A live call to `beta.skills.create` against the Foundry endpoint returned **HTTP 500**, not the
400 that the unsupported-feature documentation implies. A 500 reads as a service fault - so the
natural response is to retry, check status pages, and open a support case, when the actual answer
is "this is not supported here".

Recorded as known issue `skill-create-returns-500`. Published documentation does not establish
whether the observed 500 is tenant-specific or service-wide.

**Do not confuse this with Agent SDK filesystem skills.** Those are a completely different
mechanism - `SKILL.md` files loaded from the filesystem by the SDK - they are unaffected, they
remain fully teachable on Foundry, and notebook 36 builds them. See
[The Claude Agent SDK](09-agent-sdk.md).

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

**21 tracked capabilities in this area.**

On Hosted on Azure: 8 native, 3 partial, 1 preview, 2 custom work, 1 conflicting sources, 6 missing.

6 of these behave differently depending on hosting type: `agent-skills-api`, `code-execution`, `foundry-toolbox-tool-search`, `programmatic-tool-calling`, `web-fetch`, `web-search`. If your design depends on one of them, confirm your hosting type first - see [Models and hosting](01-models-and-hosting.md).

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `advisor-tool` | Missing | Missing | excluded<br>(deliberately out of scope) | not supported on Foundry |
| `agent-skills-api` | Missing | Preview | extension<br>(self-paced extension) | Anthropic Agent Skills API is Anthropic-hosted only on Foundry. It is separate from Foundry platform tools and filesystem skills. Historical HTTP 500 receipt retained below; API attribution needs reconciliation. |
| `azure-connector-namespace` | Custom work | Custom work | extension<br>(self-paced extension) | Connector Namespace GA; BYO images preview. Claude MCP client wiring is inferred, not validated. |
| `bash-tool` | Native | Native | extension<br>(self-paced extension) | bash_20250124; client executes a persistent shell session |
| `claude-async-tools` | Native | Native | core<br>(taught in the main path) | Client-managed asynchronous tools; version-specific shape must be checked before notebook refresh. |
| `claude-client-computer-use` | Native | Native | excluded<br>(deliberately out of scope) | Anthropic client-executed computer-use tool on 5.x; distinct from Foundry computer use and newer unavailable toolset bundles. |
| `claude-managed-agents` | Missing | Missing | excluded<br>(deliberately out of scope) | separate Anthropic hosted-agent product |
| `code-execution` | Missing | Native | extension<br>(self-paced extension) | Anthropic server-side code execution is Anthropic-hosted only on Foundry. It is separate from Foundry platform tools and filesystem skills. |
| `computer-use-and-browser-use-toolsets` | Missing | Missing | excluded<br>(deliberately out of scope) | computer_toolset_20260801 and browser_toolset_20260801 unavailable; legacy beta computer-use versions remain |
| `foundry-skills-over-mcp` | Conflicting sources | Conflicting sources | core<br>(taught in the main path) | Skills CRUD is GA in SDK 2.12 (.skills); Learn still says preview. Claude consumption through the MCP extension is inferred; shell skills are OpenAI-only. |
| `foundry-toolbox-tool-search` | Partial | Not documented | core<br>(taught in the main path) | **Azure:** A Claude prompt agent searches and calls toolbox tools (probed 2026-12-15), but a zero-match tool_search ends the whole agent run with tool_user_error; a GPT agent fails the same way. **Anthropic:** Not probed; no Anthropic-hosted Claude 5.5 deployment on the validation resource. |
| `mcp-connector-messages-api` | Preview | Preview | extension<br>(self-paced extension) | beta header mcp-client-2025-11-20; remote HTTP/SSE servers only |
| `parallel-tool-use` | Native | Native | core<br>(taught in the main path) | multiple tool_use blocks in one assistant turn; application chooses execution order |
| `partner-managed-mcp` | Custom work | Custom work | extension<br>(self-paced extension) | Snowflake, MongoDB, Databricks Genie, Cosmos DB and Oracle managed MCP; mixed GA/preview and service-specific entitlements. |
| `programmatic-tool-calling` | Missing | Native | extension<br>(self-paced extension) | programmatic tool calling is Anthropic-hosted only on Foundry. It is separate from Foundry platform tools and filesystem skills. |
| `text-editor-tool` | Native | Native | extension<br>(self-paced extension) | text_editor_20250728 for Claude 4+; client executes view/create/str_replace/insert |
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

Also mapped to this area but not built: module 15, 26, 27, 28.

**Total: 4 notebook(s), about 105 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Prerequisites and cost ceiling

| Item | Value |
| --- | --- |
| Model role | `small` (resolves to `claude-sonnet-5` in the reference environment) |
| Available deployments | `claude-sonnet-5` at 20 RPM / 20,000 ITPM, `claude-opus-5` at 40 RPM / 40,000 ITPM; OTPM is separate |
| No deployment | No Haiku deployment exists in the verified environment |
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

If Sonnet quota is exhausted, use the Opus deployment only if the facilitator has explicitly budgeted for it. The verified environment has 40 RPM / 40,000 ITPM for `claude-opus-5`, and Anthropic list pricing is higher than Sonnet.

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

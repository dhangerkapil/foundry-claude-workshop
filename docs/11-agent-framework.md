# 11 - Microsoft Agent Framework

**Labs:** notebooks 45-48 in [lab folder 13](../13-agent-framework-and-workflows/README.md). There is no Agent Framework notebook in the 01-36 sequence.
**Read first:** [09 - The Claude Agent SDK](09-agent-sdk.md)

Microsoft Agent Framework is Microsoft's multi-agent orchestration library. It can talk to Claude
through Foundry, which makes it the third way to build an agent on this stack, alongside the
Claude Agent SDK and Foundry Agent Service.

The Agent Framework core is **GA**; the Claude clients (`AnthropicFoundryClient`, `ClaudeAgent`)
are still **beta**. This page explains what exists, which parts are GA, and how the labs in lab
folder 13 pin and badge the beta adapter.

---

## Two different integrations, frequently confused

The names are similar and the distinction is architectural.

**`AnthropicFoundryClient`** treats Claude as a **model**. It is the Foundry-configured chat
client - you get Agent Framework's orchestration, and Claude is the thing being called.

```python
from agent_framework.foundry import AnthropicFoundryClient
```

That is the public import verified in the canonical sample. The implementation lives in
`agent_framework_anthropic/_foundry_client.py`. **Do not import the internal package path** in
your own code.

**`ClaudeAgent`** treats Claude as an **agent service**. It wraps the Claude Agent SDK, so you are
composing an already-agentic runtime rather than driving a model.

It **requires the Claude Code CLI installed on the machine**, configured through `CLAUDE_AGENT_*`
variables. For locked-down attendee laptops that is a real constraint, and it is one reason this
track is not core material.

---

## Authentication: Entra works, despite what the samples show

Every published Agent Framework sample for this path uses an API key. That is misleading.

**`AnthropicFoundryClient.__init__` accepts `azure_ad_token_provider`** as a first-class
constructor parameter, typed `Callable[[], str | Awaitable[str]]`, and passes it through to
`AsyncAnthropicFoundry`. This was verified by reading the client source, not inferred from
documentation.

So the Entra-only posture this workshop takes ([Models and hosting](01-models-and-hosting.md))
holds on this path too. If API-key-only samples blocked an Agent Framework evaluation, the Python client
source confirms Entra support through its token-provider constructor.

---

## Current track status

Checked 2026-12-15 against the pins in the `agent-framework` extra of `pyproject.toml`:

| Package | Pinned version | Maturity |
| --- | --- | --- |
| `agent-framework-core` | 1.27.0 | GA |
| `agent-framework-foundry` | 2.0.0 | GA |
| `agent-framework-orchestrations` | 1.4.2 | GA |
| `agent-framework-anthropic` (`AnthropicFoundryClient`) | 1.0.0b261112 | Beta |
| `agent-framework-claude` (`ClaudeAgent`) | 1.0.0b261112 | Beta |

The framework is GA; the Claude adapter is still a beta. The two maturities are separate, and the
workshop treats them separately: the labs in [lab folder 13](../13-agent-framework-and-workflows/README.md)
badge the adapter as preview, pin every subpackage exactly, and are re-run live before any pin moves.
Never install the `agent-framework` meta-package: it resolves the subpackages to whatever is newest.

`AnthropicFoundryClient` is imported from `agent_framework.foundry` (the 1.x rename moved it out of
`agent_framework.anthropic`). It reads `ANTHROPIC_FOUNDRY_API_KEY` from the environment if present,
which would silently switch it to key authentication, so the workshop helper
(`fsi_workshop.af_claude`) refuses to build a client while any key variable is set. The API surface
used by the labs is recorded in [the Agent Framework probe](probes/agent-framework.md).

An earlier version of this document rejected building these labs while the whole stack was
prerelease. The Ignite 2026 upgrade plan reverses that for notebooks 45 to 48, because the core is
now GA and only the thin Claude adapter remains beta.

### The harness and skills (notebook 47)

`create_harness_agent` (stable in core since 1.12) wraps a chat client with a set of built-in
capabilities: history, compaction, a todo list, agent modes, file memory, file access, web search,
a shell, background agents and a tool-approval middleware. Most of them are on by default. That
suits a personal assistant; a regulated desk should choose each one. Notebook 47 keeps the loop,
the history and the approval middleware, adds a skills provider, and switches off web search, file
memory, todo and modes (no shell or background agents are passed).

Skills follow the [Agent Skills](https://agentskills.io/) layout: a folder with a `SKILL.md` and
reference files. Only the name and description sit in the prompt; Claude calls `load_skill` for the
body when a question needs it, so the audit trail shows which procedure was followed. A skills
source can also expose scripts through `run_skill_script`; the workshop turns script discovery off
(`script_extensions=()`) and keeps every calculation in reviewed function tools. Skills served over
MCP from a Foundry toolbox are taught in [notebook 39](../11-tools-mcp-and-skills/README.md).

### Agent-to-agent delegation (notebook 48, extension)

A2A splits *who can do what* (an agent card: name, URL, skills, served at
`/.well-known/agent-card.json`) from *how a request travels* (A2A v1.0 JSON-RPC over HTTP, answered
with a task that has a state and a result). Notebook 48 uses that split for KYC: a Claude
orchestrator delegates to a deterministic sanctions-screening agent and a Claude adverse-media
agent, and must report a `failed` task as incomplete screening. The protocol code is real and
pinned in the `agent-framework` extra: each specialist is wrapped in Agent Framework `A2AExecutor`
(`agent-framework-a2a`, beta) and served by the `a2a-sdk` request handler on Starlette routes, and the
orchestrator calls it through Agent Framework `A2AAgent` after resolving its card. Only the carriage
is local: requests go over `httpx.ASGITransport` to the servers in the kernel, so no port is opened.
Reviewers accepted this in-memory exercise with live Claude calls on
17 December 2026. Network-hosted A2A and the Foundry agent-to-agent tool
were outside the notebook run.

---

## Purview middleware: the strongest governance story here, and why it is a demo

Microsoft Purview policy evaluation as agent middleware, enforced **per turn on both ingress and
egress**:

> The LLM is never called for a blocked prompt.

For regulated workloads this is the highest-value DLP story available on this stack. Policy
enforced before the model sees the content, using the same Purview policies that govern the rest
of the estate, is exactly what a data-protection function wants to hear.

(Import namespace is `agent_framework.microsoft`, not `agent_framework_purview`.)

**It is a demo, not a lab, and the reason is specific.** Producing a real `BLOCKED` outcome
requires:

- M365 E5 licensing
- An integrated-AI-app registration
- An active DLP policy scoped to the user
- Three admin-consented Graph permissions

Without all four, **everything is silently allowed**. The code runs, the middleware is present,
nothing is blocked, and the attendee concludes it works. That is a worse lesson than not teaching
it at all - it actively builds false confidence in a control that is not functioning.

So it is demonstrated on a recorded golden path. The audited sample targets
OpenAI; a Claude port needs its own middleware and inference validation, not
only a base-URL change. Current control deployments must satisfy the workshop's
GPT 5.5-or-later policy.

Historical source note retained 2026-12-16 from the earlier workshop
documentation; original verification date not recorded: the Purview sample at
the audited revision was described as targeting `gpt-4o-mini`. This preserves
the earlier sample observation, not a live DLP-enforcement result or a current
deployment recommendation.

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**8 tracked capabilities in this area.**

On Hosted on Azure: 3 partial, 3 preview, 2 custom work.

1 of these behave differently depending on hosting type: `copilot-sdk-byok-foundry`. If your design depends on one of them, confirm your hosting type first - see [Models and hosting](01-models-and-hosting.md).

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `a2a-orchestration` | Partial | Partial | extension<br>(self-paced extension) | A2A v1 tool GA and works Claude-to-Claude between prompt agents (probed on Hosted on Azure); Agent Framework A2AAgent beta exercised offline in notebook 48 (in-memory ASGI, accepted 2026-12-17); hosted passthrough preview not probed. |
| `agent-framework-anthropic-provider` | Preview | Preview | core<br>(taught in the main path) | Core framework 1.27 and foundry 2.0 are GA; the Claude AnthropicFoundryClient adapter remains beta (1.0.0b261112). Pin subpackages exactly. |
| `agent-framework-claude-agent` | Preview | Preview | extension<br>(self-paced extension) | agent-framework-claude; wraps the Claude Agent SDK; requires the Claude Code CLI |
| `agent-framework-core` | Partial | Partial | core<br>(taught in the main path) | Framework1.27 and foundry2.0 GA; orchestration and declarative packages are distinct from the beta Claude adapter. |
| `agent-framework-harness` | Custom work | Custom work | core<br>(taught in the main path) | create_harness_agent with skills is stable since1.12; Claude research-assistant adaptation needs a probe. |
| `agent-framework-purview-middleware` | Preview | Preview | demo<br>(shown, not run by learners) | Beta middleware; Claude wiring inferred. Facilitator tenant needs licensing, integrated-app registration, active DLP policy and admin-consented permissions. |
| `agent-framework-workflows` | Custom work | Custom work | core<br>(taught in the main path) | GA sequential, concurrent, handoff, group chat, Magentic, HITL request_info and checkpoints. Claude composition inferred. |
| `copilot-sdk-byok-foundry` | Partial | Not documented | demo<br>(shown, not run by learners) | **Azure:** Microsoft Copilot SDK BYOK anthropic provider reaches Foundry's /anthropic endpoint with an Entra bearer_token_provider; declare each deployment with its canonical model_id, or the runtime sends temperature and Claude 5.5 returns 400. **Anthropic:** Not probed; the validation resource has no Anthropic-hosted Claude 5.5 deployment. |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Choosing between the three agent paths

| | Claude Agent SDK | Foundry Agent Service | Agent Framework |
| --- | --- | --- | --- |
| Maturity on Foundry | Native, 20 capabilities verified | Native, probed live | GA core (`agent-framework-core` 1.27.0); beta Claude adapter (`agent-framework-anthropic` 1.0.0b261112) and beta A2A package |
| Runs where | Your process | Foundry-managed | Your process |
| Strength | Fine-grained permissions, hooks, bounded filesystem | Project-managed agents, Toolbox over MCP, managed identity | Multi-agent orchestration, Purview middleware |
| Built in this workshop | notebooks 30-33 | notebooks 34-36 | notebooks 45-48 (accepted 17 December 2026, in-memory A2A in 48) |

If you need **multi-agent orchestration specifically**, Agent Framework is the option that
addresses it directly, and the maturity caveat is the price. If you need one capable agent with a
defensible permission boundary, the Claude Agent SDK is more mature and better documented for this
stack. If you want agents managed as project resources with shared governed tools, that is Foundry
Agent Service.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Agent Framework with Claude on Foundry** - 60 min, 1 notebook(s). Example scenario: S09: Loan-policy assistant.

| Notebook | What it covers |
| --- | --- |
| [`45-agent-framework-claude.ipynb`](../13-agent-framework-and-workflows/45-agent-framework-claude.ipynb) | Microsoft Agent Framework with Claude on Foundry |

**AML alert to SAR draft with human approval** - 75 min, 1 notebook(s). Example scenario: S06: AML investigation and SAR drafting.

| Notebook | What it covers |
| --- | --- |
| [`46-aml-sar-workflow.ipynb`](../13-agent-framework-and-workflows/46-aml-sar-workflow.ipynb) | AML alert to SAR draft: a workflow with a human decision and checkpoints |

**Harness research and portfolio-risk assistant** - 60 min, 1 notebook(s). Example scenario: S13: Research and portfolio-risk review.

| Notebook | What it covers |
| --- | --- |
| [`47-harness-research-assistant.ipynb`](../13-agent-framework-and-workflows/47-harness-research-assistant.ipynb) | A harness agent with skills: research and portfolio-risk assistant |

**A2A KYC orchestration** - 60 min, 1 notebook(s). Example scenario: S02/S15: KYC specialist coordination and mandate-bound negotiation.

| Notebook | What it covers |
| --- | --- |
| [`48-a2a-kyc-orchestration.ipynb`](../13-agent-framework-and-workflows/48-a2a-kyc-orchestration.ipynb) | 48 (extension) - A2A: a KYC orchestrator with sanctions and adverse-media agents |

Also mapped to this area but not built: module 09, 10.

**Total: 4 notebook(s), about 255 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

### Prerequisites and cost ceiling

Use the locked workshop notebook environment with the `agent-framework` extra
installed (never the meta-package), Entra ID, and the `small` role pointing at a
Claude Haiku 5.5 deployment. No new Azure resource is created.

Every model-calling cell is behind a `BudgetGuard` checked in chat middleware (or,
for the unsupported-parameter probe, before its single SDK call), and the projected
input counts the whole serialized request: instructions, tool schemas, tool calls and
tool results. The per-run ceiling is the sum of the guards in the notebook. These are
configured limits, not measured call counts:

| Notebook | Main exercise guard | Additional guards | Ceiling per run |
| --- | --- | --- | --- |
| 45 | USD 0.05, at most 10 requests | `temperature` probe USD 0.01, 1 request; failure injection USD 0.0001 (sends nothing) | **USD 0.06** |
| 46 | USD 0.03, at most 3 requests (drafter) | `temperature` probe USD 0.01, 1 request | **USD 0.04** |
| 47 | USD 0.08, at most 16 requests | request-cap failure injection USD 0.08, 1 request; `temperature` probe USD 0.01, 1 request | **USD 0.17** |
| 48 | orchestrator USD 0.05, at most 8 requests | media reviewer USD 0.01, 3 requests; `temperature` probe USD 0.01, 1 request | **USD 0.07** |

These per-learner ceilings use configured prices. In the accepted runs on
17 December 2026, the estimated costs for 45, 46, 47 and 48 were USD 0.0011126,
0.0002747, 0.0050954 and 0.0022361 respectively. See the
[validation report](../WORKSHOP-VALIDATION-REPORT.md#results-by-notebook). Invoices can differ.

### Data classification

All data is synthetic and Public, from the shared Meridian data helper: the
loan-policy case (45), the D03 AML alert (46), a small D01 portfolio (47) and
synthetic sanctions and adverse-media files (48). Tools compute the facts in
Python; Claude writes prose from them. A person makes every decision: the BSA
officer approves a SAR draft, the advisor approves a rebalance, the analyst
dispositions a KYC match. Follow the
[responsible-AI guidance](governance/responsible-ai.md).

### Minimum live path and safe stop point

Notebook 45: steps 1-3 (tools, one agent run with audited tool calls). Notebook
46: steps 1-2 need no model and are the safe stop point; the workflow pauses in
`IDLE_WITH_PENDING_REQUESTS` with a JSON checkpoint. Notebook 47: steps 1-2
(local mandate scoring) without a model, then one harness run. Notebook 48:
steps 1-2 exercise the A2A protocol (agent cards, `SendMessage`, task states)
before any model call. On an authentication or quota error, stop model calls;
the offline steps have already shown the pattern.

### Evidence and cleanup

Use the per-notebook run sheets:
[45](facilitator/run-sheets/45-agent-framework-claude.md),
[46](facilitator/run-sheets/46-aml-sar-workflow.md),
[47](facilitator/run-sheets/47-harness-research-assistant.md) and
[48](facilitator/run-sheets/48-a2a-kyc-orchestration.md). Notebook 46 writes
checkpoints under `.artifacts/46-aml-sar/`; receipts stay gitignored. The
[cleanup inventory](delivery/cleanup.md) records local evidence; no lab creates
Azure resources.

### Knowledge check

Where does a cost ceiling belong when one agent run makes several model calls?
Why must the approval level in notebook 46 come from data, not from the model?
What does `IDLE_WITH_PENDING_REQUESTS` mean, and what resumes it? In notebook
48, which part is the real A2A protocol and which part is local carriage?

### Stretch challenge

45: add a `lendable_value` tool and a middleware that rejects arguments above the
exposure limit. 46: add a second human gate with its own checkpoint. 47: add an
`income-check` skill. 48: serve the sanctions agent on a real port and call it by
URL (not validated in this workshop).

### Accessibility notes

Every result prints as text: audit rows, workflow states, checkpoint ids, JSON
requests and ledger summaries carry their units (USD, requests, tokens). No
result relies on colour, charts or animation.

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with source
URLs and verification dates. See
[the compatibility matrix](compatibility.md).

**Back to:** [Workshop overview](README.md) | [Compatibility matrix](compatibility.md)

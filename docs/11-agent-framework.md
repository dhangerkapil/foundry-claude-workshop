# 11 - Microsoft Agent Framework

**Labs:** none. Agent Framework basics and Agent Framework workflows (catalog modules 09 and 10) are **designed, not built** - there is no notebook for them in the 01-36 sequence.
**Read first:** [09 - The Claude Agent SDK](09-agent-sdk.md)

Microsoft Agent Framework is Microsoft's multi-agent orchestration library. It can talk to Claude
through Foundry, which makes it the third way to build an agent on this stack, alongside the
Claude Agent SDK and Foundry Agent Service.

**Read this section for orientation, not for a lab.** The two labs in this track are designed and
not built, and every capability here is **prerelease**. This page explains what exists and why we
have not committed workshop material to it.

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

**`agent-framework-anthropic` has no stable release.** All 50 releases to date are prerelease
betas - latest `1.0.0b260827`. That is in direct contrast to `agent-framework-core`,
`agent-framework-openai` and `agent-framework-foundry`, which have all shipped 1.0.0.

`agent-framework-claude` is further behind: latest `1.0.0b260813`, lagging the Anthropic provider
by two weeks.

Building 90 minutes of workshop material on a package with no stable release means the material
breaks on a schedule we do not control, and an attendee who hits a beta regression mid-lab learns
nothing except that the workshop is unreliable. The other three tracks - Messages API, Agent SDK,
Foundry Agent Service - are built on surfaces that are GA or that we have probed directly.

If you do use it: **pin the version exactly**, badge the affected code, and test upgrades on a
scheduled branch rather than on a delivery date.

REJECTED: building the two Agent Framework labs (catalog modules 09 and 10) for the current
delivery, because the provider is prerelease-only
and the failure mode is a broken lab in front of a customer. They remain in
[the lab catalog](../config/lab-catalog.yaml) with `state: designed` so the gap is visible
rather than implied. They have no notebook number in the 01-36 sequence.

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

So it is demonstrated on a recorded golden path. Note also that the sample ships against
`gpt-4o-mini`, so a Claude port is real work rather than a base-URL change.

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
| `a2a-orchestration` | Partial | Partial | extension<br>(self-paced extension) | A2A v1 tool GA and works Claude-to-Claude between prompt agents (probed on Hosted on Azure); Agent Framework A2AAgent beta and hosted passthrough preview not probed. |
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
| Maturity on Foundry | Native, 20 capabilities verified | Native, probed live | **Prerelease only** |
| Runs where | Your process | Foundry-managed | Your process |
| Strength | Fine-grained permissions, hooks, bounded filesystem | Project-managed agents, Toolbox over MCP, managed identity | Multi-agent orchestration, Purview middleware |
| Built in this workshop | notebooks 30-33 | notebooks 34-36 | No |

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

**No notebooks yet.** Modules 09 and 10 and 33 and 34 and 35 and 36 cover this area but are still `designed`, not `built` - see [the lab catalog](../config/lab-catalog.yaml). This document is the material that exists today; do not plan a delivery around a notebook that is not here.

<!-- END GENERATED: notebooks -->

## Sources

All claims are rows in [`config/compatibility.yaml`](../config/compatibility.yaml) with source
URLs and verification dates. See
[the compatibility matrix](compatibility.md).

**Back to:** [Workshop overview](README.md) | [Compatibility matrix](compatibility.md)

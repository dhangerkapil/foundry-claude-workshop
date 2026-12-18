---
title: "What's new: Ignite 2026"
description: Microsoft Ignite 2026 announcements that matter for agentic AI in financial services, mapped to the workshop pillars with their status and how the workshop treats them.
audience: customer
---

Microsoft Ignite 2026 ran from 17 to 20 November 2026. This page maps the announcements that matter for agentic AI with Claude to the workshop pillars. Status is as published by Microsoft at the time of writing (December 2026); where sources disagree, the conflict is listed at the end.

**Treatment** is the curriculum category, not availability: **Core** is a lab every delivery includes. **Extension** is an optional lab that may need extra resources. **Demo** is shown by the facilitator. **Talk** is discussed only. **Out** is out of scope.

**Lab availability:** the [hands-on labs](../labs/) page lists published notebooks. A lab marked *(planned)* is not yet published. As of 18 December 2026, 60 of 62 exercises are accepted. Service logs confirmed dispatch usage for 50. In 39, demonstrate through step 5. Both procedures loaded over MCP, but the credit draft lacked the required review label. Hold 52 for missing Claude usage. Each result covers only the path exercised in that lab.

## Claude on Foundry (pillar 2)

| Announcement | Status | Treatment | Lab |
|---|---|---|---|
| Claude 5.5 family (Opus, Opus fast, Sonnet, Haiku) Hosted on Azure | GA | Core | 00, 01 |
| Messages API with the model router | Preview. Only direct calls verified | Core | 60 |
| Claude beta features: compaction, task budgets, threads, per-message effort | Beta and GA mix. Lab accepted 17 December without triggering server compaction | Core | 37 |
| Claude Code on Microsoft Foundry with native Entra auth | Documented | Core | 30 to 33 |
| Historical announcement (2026-12-14 research snapshot): Claude Fable 5.2 and Mythos 5.2 | Earlier Anthropic-hosted preview, gated | History only; outside the current model policy | |

## Tools, MCP and skills (pillar 3)

| Announcement | Status | Treatment | Lab |
|---|---|---|---|
| Foundry Toolboxes: versioned MCP endpoint and version promotion | GA. SDK run accepted 17 December | Core | 38 |
| Toolbox tool search | GA on Learn. Toolbox lab accepted 17 December | Core | 38 |
| Foundry Skills attached to a toolbox | GA in the SDK, preview on Learn. Lab did not run on 17 December because storage refused the upload | Core | 39 |
| Read-only core-banking MCP with a host approval policy | Workshop implementation over synthetic D02 | Core | 40 |
| Azure Connector Namespace (managed MCP) | GA | Talk | |
| Web IQ for adverse media and regulatory scans | GA. Claude reviewed a local fixture. Retrieval remains unverified | Extension | 44 |
| Computer use tool; skills with the shell tool | GA / preview, OpenAI models only | Out | |

## Knowledge and IQ (pillar 4)

| Announcement | Status | Treatment | Lab |
|---|---|---|---|
| Foundry IQ knowledge bases and agentic retrieval | GA | Core | 41 |
| Document-level ACLs | GA. Lab used synthetic principals | Core | 42 |
| Content Understanding 1.1 (agentic mode in preview) | GA / preview | Core | 43 |
| Knowledge base named tools; entity and topic graphs | Preview | Demo | |
| Azure AI Search renamed Foundry IQ | No API change | Talk | |

## Agent frameworks and orchestration (pillar 5)

| Announcement | Status | Treatment | Lab |
|---|---|---|---|
| Microsoft Agent Framework 1.x (the Claude client is beta) | GA. Lab accepted 17 December | Core | 45 |
| Workflows with human in the loop and checkpoints | GA. Lab accepted 17 December | Core | 46 |
| Harness agent with skills | GA. Lab accepted 17 December | Core | 47 |
| A2A tool and A2A agents | GA / beta / preview. Lab accepted 17 December with in-memory A2A transport and live Claude calls | Extension | 48 |
| Durable Task extension | GA | Talk | |

## Foundry Agent Service and hosted agents (pillar 6)

| Announcement | Status | Treatment | Lab |
|---|---|---|---|
| Hosted agents with code deploy and `azd ai agent` | GA | Core | 36, 49 |
| Network egress controls | GA; some parts preview | Core | 49 |
| Routines (schedule and triggers) | GA on Learn, preview in the SDK. Held 17 December for missing dispatch usage | Core | 50 |
| External agents | GA | Core | 53 |
| Memory stores (need Azure OpenAI models) | Preview | Extension | 51 |
| Voice agents with cascaded Claude | GA. Held 17 December for missing realtime Claude usage | Extension | 52 |
| Publish to Microsoft 365 and Teams; Autopilot agents | GA / preview | Demo | |

## Evaluate, observe and improve (pillar 7)

| Announcement | Status | Treatment | Lab |
|---|---|---|---|
| Unified agent observability with OpenTelemetry GenAI conventions | Preview and GA mix | Core | 53 |
| Agent Insights (the judge must be GPT-5.5 or later) | GA | Core | 53 |
| Cloud evaluations: rubric and multi-turn | Mixed. Lab used local SDK evaluators with a remote judge | Core | 54 |
| AI red teaming with a cloud agent target | Available. Lab used a local callback scan | Core | 55 |
| Agent optimizer | Disputed status. Lab tested a local proposal without optimizer provenance | Extension | 56 |

## Secure and govern (pillar 8)

| Announcement | Status | Treatment | Lab |
|---|---|---|---|
| Entra Agent ID, blueprints and sponsors | GA / preview | Core | 58 |
| Azure Policy for approved models (Anthropic allow-list), tools and agent kinds | GA for models; preview for the rest | Core | 58 |
| Guardrails: deployment-level filters do not cover Claude; hosted-agent configuration can fail open | Preview | Core | 49, 58 |
| Agent Control Specification and agent hooks | Open source | Core | 57 |
| Azure AI Gateway and token limits for the Anthropic Messages API | GA / preview. Policy checks ran locally | Extension | 59 |
| Purview for agents; Defender for AI services | Beta / GA | Demo / Talk | |

## Operate and cost (pillar 9)

| Announcement | Status | Treatment | Lab |
|---|---|---|---|
| Model router for Messages | Preview. The lab verified direct calls only | Core | 60 |
| Foundry Cost Control (does not cover Claude today) | Preview | Core, teaching the gap | 60 |
| Cost Management by resource; Foundry Monitor tab | GA | Core | 60 |
| Quotas (RPM, ITPM, OTPM), Data Zone, fast deployments | GA | Core | 61 |
| Azure SRE Agent | Preview | Talk | |

## Status conflicts between sources

| Item | Conflict |
|---|---|
| Multi-turn evaluation | GA (Book of News) vs public preview (Azure Updates) |
| Agent optimizer | GA (Book of News) vs limited preview (Learn) |
| Routines | GA (Learn) vs preview (SDK docstring) |
| Skills | GA in `azure-ai-projects` 2.12.0 vs preview on Learn |
| Model router Responses API | GA (Azure Updates) vs preview (Foundry blog) |
| Azure AI Gateway | GA at Ignite vs preview in a Learn table; paid billing starts 2027-01-01 |
| Microsoft MCP Server for Enterprise | GA (Book of News) vs preview and read-only (Learn) |
| Claude Opus 4.5 retirement | 2027-01-22 (Anthropic) vs 2027-02-22 (Learn) |

Sources: [What's new in Microsoft Foundry: Ignite 2026](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026/) and [What's new in Foundry Agent Service at Ignite 2026](https://devblogs.microsoft.com/foundry/whats-new-in-foundry-agent-service-at-ignite-2026/).

# Workshop diagrams

Four diagrams for the Agentic AI Immersion Workshop for Financial Services: the reference architecture, the engagement model, the Meridian story spine and the pillar map. Each one has an editable draw.io source, an SVG for the site and a PNG (2400 px wide) for slides.

| Diagram | Editable source | SVG | PNG |
|---|---|---|---|
| Reference architecture | [reference-architecture.drawio](reference-architecture.drawio) | [reference-architecture.svg](reference-architecture.svg) | [reference-architecture.png](reference-architecture.png) |
| Engagement model | [engagement-model.drawio](engagement-model.drawio) | [engagement-model.svg](engagement-model.svg) | [engagement-model.png](engagement-model.png) |
| Story spine | [story-spine.drawio](story-spine.drawio) | [story-spine.svg](story-spine.svg) | [story-spine.png](story-spine.png) |
| Pillar map | [pillar-map.drawio](pillar-map.drawio) | [pillar-map.svg](pillar-map.svg) | [pillar-map.png](pillar-map.png) |

The diagrams show the target structure of the Ignite 2026 upgrade. Some of the labs, folders and datasets they show are still planned; the [lab catalog](../../config/lab-catalog.yaml) and the lab pages on the site show what is built today.

## 1. Reference architecture

**What it shows.** How the workshop runs Claude 5.5 on Microsoft Foundry. Learners work in Jupyter notebooks with the `fsi-workshop` CLI, the Meridian FSI agents and synthetic data. Their code reaches Claude through one of three harnesses: the Messages API, the Claude Agent SDK or Microsoft Agent Framework. It calls Foundry directly with an Entra ID token, or through an optional AI gateway in API Management. Inside Microsoft Foundry, the Claude Opus, Sonnet and Haiku 5.5 deployments do the reasoning, next to the model router and one small GPT control and judge deployment. The model router (Messages API, preview) routes only to Anthropic-hosted (v1) Global Standard Claude deployments in the same Foundry resource; Data Zone routing doesn't apply to Claude. Foundry Agent Service runs hosted agents, routines and memory. Foundry Toolbox, Foundry Skills and MCP servers provide the tools, while Foundry IQ knowledge bases on Azure AI Search and Content Understanding provide knowledge and documents. Two bands underneath hold the cross-cutting services: Secure and govern, and Evaluate, observe and operate. A violet pill marks each drawn feature that uses the GPT deployment: cloud evaluations need a GPT judge (preview alternatives exist), Agent Insights uses a GPT-5.5 or later judge in this workshop, and the Foundry IQ planner, Content Understanding and memory stores need GPT models. The legend adds the agent optimizer (extension notebook 56), which uses a service-supported generation-5 GPT model at version 5.5 or later in this workshop and isn't drawn.

**Alt text:** Reference architecture for Claude 5.5 on Microsoft Foundry: workshop notebooks and apps call Claude through a harness, directly or through an optional AI gateway, into a Foundry project with models, Foundry Agent Service, tools and knowledge services. Security and governance controls apply from below, telemetry flows to evaluation and observability services, and labels mark the Foundry features that use a small GPT control and judge deployment.

![Reference architecture for Claude 5.5 on Microsoft Foundry: workshop notebooks and apps call Claude through a harness, directly or through an optional AI gateway, into a Foundry project with models, Foundry Agent Service, tools and knowledge services. Security and governance controls apply from below, telemetry flows to evaluation and observability services, and labels mark the Foundry features that use a small GPT control and judge deployment.](reference-architecture.svg)

**Prose equivalent.**

1. Learners run the lab notebooks and the `fsi-workshop` CLI (preflight and the read-only readiness assessment) against the Meridian FSI agents and the synthetic datasets D01 to D08.
2. Their harness code signs in with Entra ID, with no API keys, and calls the Messages API on Microsoft Foundry. The call goes directly, or through the AI gateway in API Management (an extension lab), which adds token limits, token metrics and MCP governance.
3. In the Foundry project, Claude Opus, Sonnet or Haiku 5.5 (Hosted on Azure or on Anthropic) does the reasoning. The model router (Messages API, preview) sends simple requests to Haiku and hard ones to Opus to lower the cost per case, but it routes only to Anthropic-hosted (v1) Global Standard Claude deployments in the same Foundry resource. Azure-hosted (v2) Claude deployments, including Data Zone ones, are outside its reach, and a router deployed as Data Zone doesn't route to Claude at all.
4. Agents run in Foundry Agent Service as hosted agents, each on its own agent identity behind an egress allow-list, or as routines with human approval; memory stores are an extension. Tools come from the Foundry Toolbox (one versioned MCP endpoint), Foundry Skills served over MCP and a read-only core-banking MCP server. Knowledge comes from Foundry IQ knowledge bases on Azure AI Search, with document-level ACLs, and from Content Understanding for loan and KYC packets.
5. One small GPT model plus `text-embedding-3-large` serves six Foundry features. The Foundry IQ planner, Content Understanding and memory stores need GPT models. Cloud evaluations need a GPT judge (preview alternatives exist), and Agent Insights uses a GPT-5.5 or later judge in this workshop. The agent optimizer in extension notebook 56, which the diagram doesn't draw, uses a service-supported generation-5 GPT model at version 5.5 or later in this workshop.
6. From below, Microsoft Entra ID, Entra Agent ID, Azure Policy, runtime policy as code (Agent Control Specification and hooks) and hosted-agent egress controls apply identity, policy and controls. OpenTelemetry traces and evaluation runs flow down to Application Insights, Agent Insights, cloud evaluations and AI red teaming, and Cost Management tracks Claude spend in CCU.

Icons are the official Azure icons from the draw.io library. Content Understanding has no dedicated icon there, so the diagram uses the Document Intelligence icon, the service it is unified with. Features with no official icon, such as Entra Agent ID or OpenTelemetry, are plain cards.

## 2. Engagement model

**What it shows.** The engagement in the style of the Zero Trust Workshop, from the first call to cleanup. Six phases run left to right, each with its time box and activities, and each hands over one artifact, shown in the violet note below it. Phase 3 repeats hands-on labs and a board session for every pillar group. A dashed path shows the readiness export being imported into the board, and a dashed loop from closeout back to the assessment shows the six-monthly reassessment. The footer lists the five proposed pillar groups, sessions A to E.

**Alt text:** Engagement model in six phases, from scoping call to teardown, each handing over an artifact: the agreed scope, the agentic-readiness.json export, a green preflight, task statuses with owners and dates, a roadmap report with the backlog in your tracker, and released quota. The readiness export is imported into the board during the immersion sessions, and customers reassess every six months.

![Engagement model in six phases, from scoping call to teardown, each handing over an artifact: the agreed scope, the agentic-readiness.json export, a green preflight, task statuses with owners and dates, a roadmap report with the backlog in your tracker, and released quota. The readiness export is imported into the board during the immersion sessions, and customers reassess every six months.](engagement-model.svg)

**Prose equivalent.**

0. **Scoping call (30 minutes):** pitch, pillar selection, tenancy (facilitator or customer tenant), synthetic-only data classification, quota and licensing. Hands over the agreed scope and attendee list.
1. **Readiness assessment (one to two weeks before):** the customer runs `fsi-workshop assess` under its own identity. The checks are read-only, send no telemetry and hash identifiers. The customer then reviews, redacts and shares `agentic-readiness.json` before the sessions.
2. **Environment (T-14 to T-1 days):** Marketplace terms, quota and RBAC, a preflight for every learner, and a dry run. Hands over a green preflight for at least 90% of learners.
3. **Immersion sessions (3 to 6 hours per pillar group):** hands-on labs, then a board session that gives every task a status, an owner and a target date. Each task has a phase (First, Then or Next) and a priority (P0 to P3). The readiness export is imported into the board, where it fills notes and suggests a status that the room confirms. Repeat for each pillar group. Hands over task statuses, owners and dates, with a board JSON export after every session.
4. **Closeout (1 hour):** walk the roadmap report with the sponsor (P0 is Immediate; P1, P2 and P3 map to 30, 60 and 90+ days), export the board as JSON and CSV, collect feedback and choose the next pillars. Hands over the roadmap report, with the backlog loaded into your tracker.
5. **Teardown (T+1 day):** inventory the workshop resources and purge soft-deleted accounts. Hands over no held quota and a verified teardown.

Customers reassess every six months, which loops back to phase 1.

## 3. Story spine

**What it shows.** The Meridian Financial Group story, "From front door to examiner", as eight acts from left to right, each with its beat and scenarios. Under the acts, one row per anchor customer (A1 to A5) marks the acts in which that customer appears. One row per dataset (D01 to D08) marks the acts that use it, and the last rows give the pillars and the new lab folders (10 to 18) that each act draws on. A band at the bottom shows the capstone, which replays A1 end to end.

**Alt text:** Story spine of the Meridian bank in eight acts, from opening the door through credit, service, payments, financial crime, the examiner, growth side tracks and operations. Rows show where anchor customers A1 to A5 appear, which datasets D01 to D08 each act uses, and which pillars and new lab folders 10 to 18 each act maps to, ending with the capstone in folder 18.

![Story spine of the Meridian bank in eight acts, from opening the door through credit, service, payments, financial crime, the examiner, growth side tracks and operations. Rows show where anchor customers A1 to A5 appear, which datasets D01 to D08 each act uses, and which pillars and new lab folders 10 to 18 each act maps to, ending with the capstone in folder 18.](story-spine.svg)

**Prose equivalent.** D01 (customers and the crosswalk) gives every act its shared keys.

| Act | Beat | Scenarios | Anchors | Datasets | Pillars | New folders |
|---|---|---|---|---|---|---|
| 1 Open the door | Onboard A1, A3 and A4: extract, screen, route to EDD | S02, S01 | A1, A3, A4 | D01 | 1 Foundations, 4 Knowledge and IQ | 12 |
| 2 Extend credit | A1's loan packet: policy check, then memo and covenants | S03, S04, S09 | A1 | D01, D04, D05 | 2 Claude on Foundry, 4 Knowledge and IQ | 10, 12 |
| 3 Serve | A2 complains, then calls the contact centre | S01, S08 | A2 | D01, D06 | 6 Hosted and voice agents, 7 Evaluate | 14, 15 |
| 4 Move money | Disputes, treasury and the $10K rule | S16, S07 | none named | D01, D02, D07 | 3 Tools, MCP and skills, 8 Secure and govern | 11, 16 |
| 5 Catch bad actors | A2's card fraud; AML to SAR for A1 and A3 | S05, S06 | A1, A2, A3 | D01, D02, D03 | 5 Frameworks, 6 Hosted and voice agents | 13, 14 |
| 6 Face the examiner | Regulatory change, evidence pack and surveillance | S10, S14, S20 | none named | D01, D08 | 7 Evaluate, 8 Secure and govern, 9 Operate and cost | 15, 16, 17 |
| 7 Grow (side tracks) | Wealth, insurance and markets | S18, S19, S11, S12, S13, S15 | A5 (side track) | D01 | 5 Frameworks | 13 |
| 8 Operate | Cost per case, router and quotas | S20, S08 | none named | D01, D06, D08 | 9 Operate and cost | 17 |

The capstone (folder 18, notebook 62) replays A1 end to end and finishes with the evidence pack and the board export.

Two marks are derived rather than stated in the story outline. Each dataset mark matches the dataset's purpose to the scenarios of that act, and each act's lab folders follow from the pillars named for it. A5 (the Harborview household, a policyholder) has no named beat, so the diagram shows it with a dashed outline in the insurance side track of act 7.

## 4. Pillar map

**What it shows.** The nine pillars as a three-by-three grid, numbered in board order, plus the capstone. Each card gives the pillar name, its proposed session (A to E) and its board task prefix. It lists the existing lab folders (00 to 09, notebooks 01 to 36) and the new folder from this upgrade (10 to 18, notebooks 37 to 62). Secure and govern, and Operate and cost, have no existing lab folder; their existing material is the governance pack and the delivery docs. The capstone band shows folder 18 with notebook 62. The task catalog files it under Operate and cost, and it runs in session E with closeout.

**Alt text:** Pillar map of the nine workshop pillars plus the capstone, showing for each pillar its session, its task prefix, its existing lab folders with notebooks 01 to 36 and its new lab folder with notebooks 37 to 62. Six notebooks, 44, 48, 51, 52, 56 and 59, are optional extensions.

![Pillar map of the nine workshop pillars plus the capstone, showing for each pillar its session, its task prefix, its existing lab folders with notebooks 01 to 36 and its new lab folder with notebooks 37 to 62. Six notebooks, 44, 48, 51, 52, 56 and 59, are optional extensions.](pillar-map.svg)

**Prose equivalent.**

| # | Pillar | Session | Tasks | Existing folders (notebooks) | New folder (notebooks) |
|---|---|---|---|---|---|
| 1 | Foundations and readiness | A | FND | 00-setup (setup and preflight), 01-messages-api (01 to 05) | none |
| 2 | Claude on Foundry: model fundamentals | A | CLD | 02-prompting-and-context (06 to 09), 03-structured-outputs (10 to 13), 05-model-behaviour (18 to 21) | 10-claude-advanced (37) |
| 3 | Tools, MCP and skills | B | TLS | 06-tool-use (22 to 25) | 11-tools-mcp-and-skills (38 to 40) |
| 4 | Knowledge and IQ | B | KNW | 04-documents-and-citations (14 to 17) | 12-knowledge-and-iq (41 to 44) |
| 5 | Agent frameworks and orchestration | C | ORC | 08-claude-agent-sdk (30 to 33) | 13-agent-framework-and-workflows (45 to 48) |
| 6 | Foundry Agent Service and hosted agents | C | HST | 09-foundry-agent-service (34 to 36) | 14-hosted-and-voice-agents (49 to 52) |
| 7 | Evaluate, observe and improve | D | EVL | 07-safety-and-evaluation (26 to 29) | 15-evaluate-observe-improve (53 to 56) |
| 8 | Secure and govern | D | SEC | none; the governance pack in docs/governance | 16-secure-and-govern (57 to 59) |
| 9 | Operate and cost | E | OPS | none; the delivery docs in docs/delivery | 17-operate-and-cost (60 and 61) |
| Capstone | From front door to examiner | E | catalogued with OPS | none | 18-capstone (62) |

## Sources

- Pillar names, task prefixes and lab folders: the task catalog in [catalog/tasks](../../catalog/tasks/).
- The services each lab uses and their GPT dependencies: the prerequisites of the matching tasks in the same catalog (for example the Foundry IQ, Content Understanding, memory and Agent Insights tasks) and the site's [what's new](../../site/src/content/docs/whats-new.md) page.
- The model router's hosting limits, the evaluation judge and the agent optimizer: the Microsoft Learn pages linked from tasks OPS-001, EVL-005 and EVL-008 in the same catalog.
- Engagement phases, time boxes, outputs and session groupings: the [workshop guide](../../site/src/content/docs/guide/index.mdx) and the [delivery guide](../../site/src/content/docs/guide/delivery-guide.md).
- Notebooks 37 to 62, their folders and the extension notebooks: the site's [planned labs list](../../site/src/data/planned-labs.json).
- Story acts, anchor customers, scenarios and datasets: the Meridian story design, summarized in the capstone task of the Operate and cost pillar.

## Editing and exporting

- Open the `.drawio` file in the draw.io desktop app or at diagrams.net. Cards are grouped, so moving a card moves its text and icon.
- Labels are plain text (`html=0`), so the SVG export contains real, searchable SVG text. Keep them that way: break lines by hand instead of turning on word wrap or formatted text, both of which switch the export to HTML labels.
- Keep the house style: a white background; steel blue (`#4682B4`, `#2F5D8A`, `#DCE8F3`) and muted violet (`#7E6BA8`, `#EEE9F6`, with `#5B4B8A` for text and pills); text in `#1F2937`; Segoe UI with Helvetica Neue and Arial as fallbacks; no label smaller than 16 px. No red or green fills; the official Azure icons keep their own colours.
- Meaning never rests on colour alone: GPT dependencies carry a "GPT judge", "GPT planner" or "GPT models" label, optional extensions have a dashed outline that the legend names, and existing and new folders sit under "Existing" and "New in this upgrade" headings.
- Export with the draw.io desktop command line, from the repository root:

```text
draw.io -x -f svg --theme light --embed-svg-images --embed-diagram -b 32 -o docs/diagrams/NAME.svg docs/diagrams/NAME.drawio
draw.io -x -f png --theme light --width 2400 -b 32 -o docs/diagrams/NAME.png docs/diagrams/NAME.drawio
```

`--embed-svg-images` matters: without it, the SVG points at Azure icon paths that exist only inside draw.io. `--theme light` keeps the white background in dark-mode viewers. Before you commit, view the PNG and fix any overlap or clipped label.

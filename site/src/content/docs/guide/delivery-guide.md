---
title: Delivery guide
description: How to deliver the Agentic AI Immersion Workshop for Financial Services. Overview, purpose, target customer, stakeholders, engagement model, tenancy, data handling and success criteria.
audience: customer
sidebar:
  order: 2
---

This is the customer edition of the delivery guide. It follows the skeleton of the [Zero Trust Workshop delivery guide](https://microsoft.github.io/zerotrustassessment/docs/workshop-guidance/delivery-guide). The facilitator runbook, per-lab run sheets and objection handling are in the separate facilitator edition.

## 1. Overview

The Agentic AI Immersion Workshop helps a bank or insurer move from interest in agentic AI to a prioritized, owned roadmap. It combines three tools:

- **Hands-on labs** on Claude on Microsoft Foundry, Microsoft Agent Framework and Foundry Agent Service, using synthetic data from one fictional bank (Meridian) and one story: from the front door to the examiner.
- **A readiness assessment** with read-only checks of your Azure and Microsoft Foundry setup.
- **A workshop board** with a catalog of tasks across nine pillars, which produces a roadmap report.

The nine pillars are: Foundations and readiness; Claude on Foundry; Tools, MCP and skills; Knowledge and IQ; Agent frameworks and orchestration; Foundry Agent Service and hosted agents; Evaluate, observe and improve; Secure and govern; Operate and cost. See the [pillars](../../pillars/).

**Outputs:** task statuses with owners and dates, a roadmap report, a JSON and CSV export for your tracker, and a working PoC pattern for each pillar you chose.

## 2. Purpose

Agentic AI raises questions that a single demo cannot answer: which model hosting fits your residency rules, who owns an agent's identity, how you evaluate and monitor it under model risk management, and what it costs per case. The workshop puts the platform in your engineers' hands and the decisions in front of the people who own them, in the same room.

## 3. Target customer

- A bank, insurer or capital-markets firm with an **eligible Azure subscription** (Enterprise or MCA-E recommended; free trial, student and credit-based subscriptions are not eligible for Claude on Microsoft Foundry).
- A **named model risk owner** who will attend the evaluation and governance sessions.
- An **intent to build a PoC or MVP** in the next two quarters.

## 4. Alignment

- **Microsoft Learn:** every task links to the Microsoft Foundry and Claude documentation it depends on.
- **Zero Trust Workshop:** tasks in Secure and govern, Evaluate and others cross-reference the [Zero Trust Workshop AI pillar](https://learn.microsoft.com/en-us/security/zero-trust/workshop-zero-trust-ai-security) by task ID. Run both workshops together if your security team already uses Zero Trust.
- **Regulatory anchors:** the workshop names SR 26-2 for model risk management and presents other regimes (DORA, EU AI Act, local conduct rules) as prompts for your counsel's review, not as legal advice.

## 5. Stakeholders by session

| Session | Must attend | Should attend |
|---|---|---|
| Scoping call | Sponsor (CDO or CIO), head of the AI platform | Workshop facilitator |
| A: Foundations, Claude on Foundry | Head of the AI platform, platform engineers | Data protection officer |
| B: Tools and MCP, Knowledge and IQ | Platform engineers, business-line owners | Data owners, IAM architect |
| C: Frameworks, hosted agents | Platform engineers, solution architects | Business-line owners |
| D: Evaluate, Secure and govern | Model risk management, CISO or security architecture, compliance or MLRO | SOC lead, third-party risk |
| E: Operate and cost, closeout | Sponsor, head of the AI platform, FinOps | Procurement |

## 6. Engagement model

<div data-diagram="engagement-model"></div>

| Phase | Activities | Output | Time box |
|---|---|---|---|
| 0 Scoping call | Pitch, pillar selection, tenancy choice, data classification (synthetic only), quota and licensing | Agreed scope and attendee list | 30 minutes |
| 1 Readiness assessment | You run the assessment under your own identity, then review, redact and share the export | Export received before the sessions | 1 to 2 weeks before |
| 2 Environment | Marketplace terms, quota, RBAC, preflight, dry run | Preflight green | T-14 to T-1 days |
| 3 Immersion sessions (per pillar group) | Hands-on labs, then a board session for those pillars | Task statuses, owners and dates | 3 to 6 hours each |
| 4 Closeout | Roadmap review, JSON and CSV export, feedback, next pillars | Backlog loaded into your tracker | 1 hour |
| 5 Teardown | Inventory of workshop resources; purge soft-deleted accounts | No held quota | T+1 day |

These time boxes start from the Zero Trust Workshop's reference points and are calibrated in each dry run.

## 7. Session structure per pillar

1. **Frame (15 minutes):** why the pillar matters in financial services, and the decisions it forces.
2. **Labs (60 to 180 minutes):** the hands-on labs listed on the pillar page.
3. **Board (45 to 90 minutes):** walk each task; agree a status, an owner and a target date; capture risks and follow-ups.
4. **Wrap (10 minutes):** export the board and confirm the next session.

## 8. Tenancy and prerequisites

- **Facilitator tenant (default):** the facilitator provisions one shared Microsoft Foundry resource with shared Claude deployments; learners get the Foundry User role on that resource through an Entra group. Learners never accept Marketplace terms or create resources.
- **Customer tenant:** possible when you already have an eligible subscription, Claude deployments and quota. Your cloud governance team accepts the Marketplace offer once.
- **Every learner needs:** an Entra ID account, Python 3.11 or later, VS Code with Jupyter, and the Azure CLI. Authentication is Entra ID only; there are no API keys.
- **Tenant-gated features** (Work IQ, Fabric IQ, Autopilot agents, Agent 365) are shown as facilitator demos.

## 9. Data handling and governance pack

- **Synthetic data only.** Every lab uses the synthetic Meridian datasets. Never paste customer data into a lab.
- **What leaves the learner's machine:** prompts and synthetic records sent to your Claude deployment, and traces sent to your own Application Insights.
- **Hosting:** Claude 5.5 models can be Hosted on Azure; Anthropic-hosted models make Anthropic a data processor. The workshop records which one you use.
- The governance pack covers data handling, responsible AI, the threat model and a Claude residency one-pager. See the [governance folder](https://github.com/dhangerkapil/foundry-claude-workshop/tree/main/docs/governance).

## 10. Readiness assessment guide

The readiness assessment is described on the [Assess](../../assess/) page. In short: it reads configuration only (GET requests, plus Resource Graph and log queries), makes no billable model call unless you ask for one, sends no telemetry, records every API call it made in the export and hashes identifiers. You decide what to share.

## 11. Closeout, roadmap export and feedback

- Export the board as JSON (for the next session) and CSV (for your tracker).
- Review the roadmap report: Immediate (P0), then 30, 60 and 90+ days.
- Complete the feedback form and choose your next pillars.

## 12. Success criteria

- The readiness export arrives before the sessions, and preflight passes for at least 90% of learners.
- Every P0 task in Secure and govern is reviewed, and at least 80% of tasks have an owner and a date.
- Hosting and residency, the content-safety path and the quota plan are recorded with owners.
- No customer data enters the environment, and teardown is verified.
- The backlog is loaded into your tracker.

## Appendices

- **Catalog version history:** the task catalog is versioned with the repository; see the [CHANGELOG](https://github.com/dhangerkapil/foundry-claude-workshop/blob/main/CHANGELOG.md).
- **Known issues:** see [What's new](../../whats-new/) for status conflicts between sources.
- **Statuses:** the 13 task statuses are listed in the [task catalog](../../tasks/).

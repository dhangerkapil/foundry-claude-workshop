# 14 - Secure and govern

**Status:** designed. The pillar README and catalog reserve the learning path;
the new notebooks have not been built or live-validated.
**Read first:** [Safety and evaluation](08-safety-and-evaluation.md) and
[Microsoft Agent Framework](11-agent-framework.md).

Meridian's payment assistant may prepare a transfer, but a transfer over $10,000
needs a separate approver. A hardship case goes to a person, and sensitive fields
are withheld from tools that do not need them. The planned labs make those
boundaries inspectable through host-side policy, agent identity and gateway
evidence.

## Put controls at the boundary they can enforce

Claude deployments do not receive Foundry's deployment-time content filtering.
Hosted-agent `rai_config` is a separate preview surface, and Claude coverage and
fail-open behavior require a negative probe. Retain the application policy gate
and an explicit human approval boundary.

Agent Control Specification and agent-hooks express host-side rules. Their
presence is not evidence of enforcement: acceptance must include a denied tool
call and proof that the protected action did not occur. Maker and checker use
separate identities. Hosted-agent inference roles are assigned at the Foundry
account scope, with the exact required role verified against the deployment.

Approved-model Azure Policy is GA, while tools and agent-kind policy coverage
has preview constraints. The workshop's policy examples use a dedicated demo
resource group and Audit effect. The gateway extension covers Anthropic Messages
on supported APIM v2 tiers, including token limits and metrics. Purview remains
a facilitator-tenant demo with licensing, consent and a functioning DLP policy
as prerequisites.

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**6 tracked capabilities in this area.**

On Hosted on Azure: 3 partial, 1 preview, 2 custom work.

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `aca-sandboxes` | Custom work | Custom work | extension<br>(self-paced extension) | ACA Sandboxes GA since2026-09-23; ACA Express is a related deployment path. Claude-generated code integration inferred, with deny-by-default egress. |
| `acs-agent-hooks` | Custom work | Custom work | core<br>(taught in the main path) | OSS Agent Control Specification and agent-hooks; managed agent controls require sign-up. Enforce host-side approval, hardship handoff and PII withholding. |
| `azure-ai-gateway-claude` | Partial | Partial | extension<br>(self-paced extension) | AI Gateway GA; Anthropic Messages backend and llm-token-limit / llm-emit-token-metric on APIM v2 tiers. MCP gateway features have separate maturity. |
| `azure-policy-approved-agents` | Partial | Partial | core<br>(taught in the main path) | Model policies GA; tools and agent-kind policies preview. Anthropic allow-list; workshop uses isolated Audit scope only. |
| `entra-agent-id` | Partial | Partial | core<br>(taught in the main path) | Model-independent agent identity; blueprints/sponsors have GA/preview surfaces. Hosted runtimes need Foundry User at account scope. |
| `foundry-hosted-agent-rai-config` | Preview | Preview | core<br>(taught in the main path) | Hosted-agent runtime rai_config preview; probed on a Claude hosted agent (responses protocol) - DefaultV2 blocked a jailbreak at input stage. A nonexistent policy was rejected at deploy time here; the invocations-protocol fail-open case is untested. No Claude deployment filter. |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**No notebooks yet.** Modules 45 and 46 and 47 cover this area but are still `designed`, not `built` - see [the lab catalog](../config/lab-catalog.yaml). This document is the material that exists today; do not plan a delivery around a notebook that is not here.

<!-- END GENERATED: notebooks -->

See the planned sequence in [Secure and govern](../16-secure-and-govern/README.md).
Reserved notebook names do not mean these controls have been tested here.

## Running this in practice

This is preparation guidance. Built labs must include both allow and deny
evidence, their cost bounds and their facilitator run sheets.

### Prerequisites and cost ceiling

Use Entra identities, a Claude deployment and the separate governance
environment. The ACS wheel requires Linux x86_64. Policy demonstrations require
assignment rights in the dedicated demo resource group; the optional gateway
exercise requires a supported APIM v2 or AI Gateway instance. Set token and
resource budgets before provisioning. No measured ceiling is claimed yet.

### Data classification

Use synthetic transfer requests and fabricated sensitive fields. Record the
decision and the minimum evidence needed to review it; do not commit identity
IDs, tenant identifiers, credentials or real account information.

### Minimum live path and safe stop point

No new live path is published yet. The first checkpoint will be a denied
synthetic tool request with evidence that the tool did not run. Stop before
expanding policy scope or granting additional privileges.

### Knowledge check

Why does an HTTP 200 from a hosted agent fail to prove that its guardrail worked?
Identify the principal allowed to propose an action and the principal allowed
to approve it.

### Stretch challenge

Design a test where an approval expires or is replayed for a different transfer.
The protected action must remain blocked without a fresh, matching decision.

### Accessibility notes

Explain each policy result in text, including the blocked action and next step.
Keep policy tables and identity diagrams available as a readable prose flow.

## Sources

The [compatibility matrix](compatibility.md) records the planned capabilities,
per-capability evidence and verification dates.
Primary sources include [Claude in Foundry](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models),
[guardrails](https://learn.microsoft.com/azure/foundry/guardrails/guardrails-overview)
and [hosted-agent guardrails](https://learn.microsoft.com/azure/foundry/agents/how-to/add-hosted-agent-guardrails).

**Back to:** [Workshop overview](README.md) | [Compatibility matrix](compatibility.md)

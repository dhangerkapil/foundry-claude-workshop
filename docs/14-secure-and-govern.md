# 14 - Secure and govern

**Labs:** notebooks 57-59 in [lab folder 16](../16-secure-and-govern/README.md).
**Reviewers accepted notebooks 57 to 59 on 17 December 2026.** The exercises
covered payment controls, model inventory and direct Claude calls. In 59
the gateway policies ran through local checks only. The team provisioned
neither APIM v2 nor AI Gateway. See the
[validation report](../WORKSHOP-VALIDATION-REPORT.md#results-by-notebook).
**Read first:** [Safety and evaluation](08-safety-and-evaluation.md) and
[Microsoft Agent Framework](11-agent-framework.md).

Meridian's payment assistant may prepare a transfer but can never approve or
release it. A transfer of $10,000 or more needs approval from an eligible human
checker independent of the maker. A hardship case goes to a person, and sensitive fields
are withheld from tools that do not need them. The labs make those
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

The three labs apply this in order:

- **57, runtime policy as code.** A payment-control manifest runs in Agent
  Control Specification (Linux x86_64: WSL or the devcontainer) and in a Python
  reference evaluator, and both must agree case by case. For $10,000 or more,
  the gate denies release before the tool runs if an eligible independent
  checker has not approved the transfer. The maker's own approval never counts.
- **58, identity and approved models.** The payments agent has its own identity
  and no checker rights; estate gaps (no Entra Agent ID, no owner, not in the
  model inventory) are listed by agent id. The built-in approved-models policy
  is assigned with the Audit effect at a dedicated `fsiws-gov-rg` only, and a
  local mirror of its rule shows why a publisher allow-list is not version
  approval.
- **59, the gateway.** Each agent's USD budget becomes its own
  `llm-token-limit` token quota, counted against the agent's validated Entra
  identity rather than a shared subscription bucket. Monthly quota exhaustion
  returns 403; per-minute bursts return 429. The gateway would stop two
  over-budget agents but cannot stop two others that call Foundry directly. An
  MCP allow-list checks the JSON-RPC envelope, keeps payment write tools out of
  reach and answers every refusal with a JSON-RPC error carrying the request
  id. The policy XML is checked locally, not on a live gateway.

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

**Runtime policy with ACS and Claude hooks** - 45 min, 1 notebook(s). Example scenario: S16: Payment maker-checker controls.

| Notebook | What it covers |
| --- | --- |
| [`57-runtime-policy-acs-hooks.ipynb`](../16-secure-and-govern/57-runtime-policy-acs-hooks.ipynb) | Runtime policy as code around Claude: Agent Control Specification and hooks |

**Agent identity and approved-model governance** - 40 min, 1 notebook(s). Example scenario: S20: Identity and approved-model controls for the agent estate.

| Notebook | What it covers |
| --- | --- |
| [`58-agent-identity-approved-models.ipynb`](../16-secure-and-govern/58-agent-identity-approved-models.ipynb) | Agent identity and approved-model governance for Claude |

**AI Gateway in front of Claude** - 45 min, 1 notebook(s). Example scenario: S20: Governed model and MCP access.

| Notebook | What it covers |
| --- | --- |
| [`59-ai-gateway-claude.ipynb`](../16-secure-and-govern/59-ai-gateway-claude.ipynb) | AI Gateway in front of Claude: token limits, metrics and MCP governance |

**Total: 3 notebook(s), about 130 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

See the sequence in [Secure and govern](../16-secure-and-govern/README.md).
Generated notebooks do not mean every control has been tested live here; the folder
README lists the evidence recorded so far.

## Running this in practice

This is preparation guidance. Built labs must include both allow and deny
evidence, their cost bounds and their facilitator run sheets.

### Prerequisites and cost ceiling

Use Entra identities, a Claude Haiku 5.5 deployment and, for notebook 57, the
separate governance environment (the ACS wheel requires Linux x86_64). Notebook
58 step 4 needs Resource Policy Contributor on a dedicated `fsiws-gov-rg`;
without it the learner reads the facilitator's assignment. Notebook 59 needs no
gateway. Each notebook enforces its Claude spend with `BudgetGuard` before the
request: USD 0.05 (57), 0.02 (58) and 0.01 (59). The policy assignment and its
resource group have no running cost.

### Data classification

Use synthetic transfer requests and fabricated sensitive fields. Record the
decision and the minimum evidence needed to review it; do not commit identity
IDs, tenant identifiers, credentials or real account information.

### Minimum live path and safe stop point

Notebook 57: stop after the denied over-limit transfer and the parity table,
which show the tool did not run. Notebook 58: stop after step 3, with identity,
estate and approved-model findings. Notebook 59: stop after step 4, with quota
outcomes, chargeback and both policies. Never expand policy scope beyond the
dedicated group or switch Audit to Deny.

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

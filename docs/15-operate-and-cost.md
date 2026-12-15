# 15 - Operate and cost

**Status:** designed. The pillar README and catalog reserve the learning path;
the new notebooks have not been built or live-validated.
**Read first:** [Models and hosting](01-models-and-hosting.md) and
[Model behaviour](06-model-behaviour.md).

Meridian wants a defensible cost per resolved case and a contact-centre service
that survives a busy period. The planned path compares routing choices, accounts
for input and output limits, and preserves an explicit policy when a model is
throttled or unavailable.

## Measure the routes and limits that actually apply to Claude

The model router's Messages route is preview and uses `model="auto"`. Claude
routing requires Anthropic-hosted version 1 Global Standard deployments in the
same resource; a Data Zone router does not route to Claude. A deployment's
hosting version and residency choice therefore constrain the routing experiment.

Foundry Cost Control is preview and explicitly excludes Claude. An enabled
budget there does not cap Claude spend. The planned exercise pairs measured
token usage and Cost Management's CCU accounting with application budgets; the
gateway extension adds token limits where the Anthropic Messages route is
supported. A cost report is not an enforcement control.

Capacity planning needs RPM, input TPM and output TPM separately. Retries must
back off on 429, and client-side fallback must preserve the approved model and
data boundary. Fast deployments, region availability and retirement dates are
independent inputs to the plan, not permanent capacity guarantees.

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**4 tracked capabilities in this area.**

On Hosted on Azure: 2 native, 2 missing.

2 of these behave differently depending on hosting type: `claude-data-zone-us`, `foundry-model-router-messages`. If your design depends on one of them, confirm your hosting type first - see [Models and hosting](01-models-and-hosting.md).

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `claude-data-zone-us` | Native | Missing | core<br>(taught in the main path) | **Azure:** US Data Zone option, with a 10% premium; verify model and regional availability. **Anthropic:** Data Zone is not available for this hosting option. |
| `foundry-cost-controls` | Missing | Missing | core<br>(taught in the main path) | Foundry cost controls preview explicitly excludes Claude and DeepSeek. Use CCU monitoring plus application budgets or eligible AI Gateway token limits. |
| `foundry-cost-management` | Native | Native | core<br>(taught in the main path) | Cost Management tracks Claude CCU at $0.01/CCU; Foundry Monitor and resource tags support attribution, not a hard per-case budget. |
| `foundry-model-router-messages` | Missing | Preview | core<br>(taught in the main path) | **Azure:** Claude routing does not target v2 or Data Zone deployments; with only Azure-hosted Claude deployments the router returns 400 under both API versions (probed). **Anthropic:** Messages preview with model=auto; v1 Global Standard deployments in the same Foundry resource only. Responses GA does not imply Claude support. Not probed live; a v1 deployment needs provider attestation data. |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**No notebooks yet.** Modules 20 and 21 and 48 and 49 and 50 cover this area but are still `designed`, not `built` - see [the lab catalog](../config/lab-catalog.yaml). This document is the material that exists today; do not plan a delivery around a notebook that is not here.

<!-- END GENERATED: notebooks -->

See the planned sequence in [Operate and cost](../17-operate-and-cost/README.md)
and the [capstone](../18-capstone/README.md). These reservations do not add new
runnable notebooks yet.

## Running this in practice

This is preparation guidance. Built labs will add observed usage, per-run cost
estimates and a facilitator run sheet with a tested stop point.

### Prerequisites and cost ceiling

Use Entra access to the intended Foundry resource and its quota and cost views.
The router exercise requires an eligible Anthropic-hosted version 1 Global
Standard Claude deployment. Set request and token caps before the first call;
do not use a load test to discover quota. No live cost ceiling is claimed for
the designed labs.

### Data classification

Use synthetic cases and aggregate token and cost records. Keep real subscription
IDs, billing identifiers and endpoint names out of committed reports.

### Minimum live path and safe stop point

No new live path is published yet. The first checkpoint will compare a bounded
request's chosen deployment, usage and cost estimate. Stop after a throttle
response and inspect the retry policy before issuing more work.

### Knowledge check

Which control caps Claude usage, and which service only reports the cost?
Explain why spare input-token quota does not guarantee spare output-token quota.

### Stretch challenge

Specify a fallback table that keeps a Data Zone workload inside its approved
boundary even when the preferred deployment is unavailable.

### Accessibility notes

Show usage, quota and cost as labelled numeric tables alongside charts. Include
the unit, time window and model for every figure so the result can be read
without relying on colour or a portal tooltip.

## Sources

The [compatibility matrix](compatibility.md) records the planned capabilities,
per-capability evidence and verification dates.
Primary sources include [model router APIs](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-apis),
[cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls)
and [Claude in Foundry](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models).

**Back to:** [Workshop overview](README.md) | [Compatibility matrix](compatibility.md)

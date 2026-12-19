# Claude on Microsoft Foundry: data residency and responsibility

| Field | Value |
| --- | --- |
| Audience | Customer architects, security, privacy, risk, procurement, and data-protection teams |
| Last verified | 2026-09-02 |
| Scope | Claude models purchased through Microsoft Foundry |
| Status | Architecture briefing handout; not a compliance determination |

## Executive answer

Microsoft Foundry offers two Claude hosting versions. **Anthropic is the seller, operator, and independent data processor for both.** Hosted on Azure keeps inference and data at rest on Azure under the selected geography/deployment scope, subject to the safety-review exception below. Hosted on Anthropic can process data outside Azure and outside the selected Azure region.

The hosting selection is therefore a data-processing and feature decision, not only a deployment setting.

## Hosting comparison

| Question | Hosted on Azure (version 2) | Hosted on Anthropic (version 1) |
| --- | --- | --- |
| Who sells and operates Claude? | Anthropic | Anthropic |
| Who processes prompts and outputs? | Anthropic as independent data processor | Anthropic as independent data processor |
| Where does inference run? | Anthropic-operated service on Azure infrastructure | Anthropic infrastructure outside Azure |
| Where is data at rest? | Selected Azure geography | Governed by Anthropic terms; can be outside Azure/selected region |
| Can data leave the selected boundary? | Usage metadata and content flagged by Anthropic safety systems can go to Anthropic; personnel review is exceptions-only | Prompts/outputs can be processed outside Azure |
| Deployment choices | Global Standard; US Data Zone Standard for eligible models | Global Standard |
| API breadth | Core set; several newer features unavailable | Broader Claude feature set |
| SLA owner | Anthropic | Anthropic |
| Support entry point | Microsoft Support | Microsoft Support |
| Billing | Azure Marketplace, Claude Consumption Units, MACC-eligible | Same |

## Current region snapshot

### Hosted on Azure, Global Standard

`centralus`, `eastus`, `eastus2`, `northcentralus`, `southcentralus`, `westcentralus`, `westus`, `westus3`, `swedencentral`

### Hosted on Anthropic, Global Standard

`eastus2`, `swedencentral`

### Data Zone Standard

US only for eligible Azure-hosted deployments (check the Learn region table per model; the 5.5 models' Data Zone availability differs by hosting version). Anthropic documents this as the deployment-level equivalent of `inference_geo: "us"` and applies a 1.1x token-price multiplier.

### Regional implications

- Sweden Central is the only European region in the current Claude table.
- The current tables contain no Claude deployment rows for Asia Pacific or Middle East and Africa.
- Region availability is volatile. Re-check the current model/region table before every workshop or customer architecture decision.

## Controls that are not automatic

- Microsoft Learn says Foundry does not provide built-in content filtering for Claude at model deployment.
- Raw Messages API, Agent Framework, and local Claude Agent SDK applications need explicit application-layer input/output safety checks.
- Foundry documents preview guardrails for hosted agents. An attached RAI policy screens hosted-agent input and output; it is separate from model-deployment filtering.
- Hosted-on-Anthropic Files and Skills features have their own retention and workspace-isolation considerations.
- Zero data retention is Anthropic-managed at subscription level and feature eligibility varies. Do not describe it as a self-service Microsoft Foundry toggle.

## Architecture validation requirements

| Question | Current status | Required action |
| --- | --- | --- |
| Claude-specific private endpoint behavior, Hosted on Azure | Not documented | Run the Phase 0 private-network spike |
| Private networking when inference is Hosted on Anthropic | Not documented | Obtain written architecture guidance before claiming boundary containment |
| Foundry hosted-agent guardrails | Preview | Attach the required RAI policy and acceptance-test input and output controls |
| Customer-specific ZDR eligibility | External/subscription-specific | Confirm with Anthropic and review each required feature |
| Customer regulatory applicability | Customer-specific | Legal/compliance/DPO review; workshop does not certify |

## Questions for the customer decision record

1. Which data classifications can the PoC process?
2. Is Azure-only inference required, or is Anthropic-hosted processing acceptable?
3. Is US Data Zone required, and has the 1.1x price impact been accepted?
4. Can safety-flagged content be reviewed by Anthropic personnel on an exceptions basis?
5. Which party owns the SLA and incident escalation?
6. Are Files, Skills, code execution, or programmatic tool calling required?
7. What application-layer content-safety controls are required?
8. What private-network evidence is required before the PoC?
9. Is ZDR required, and are all selected features eligible?
10. What exit, retention, audit, and third-party-risk artifacts are required?

## Primary sources

- [Microsoft Learn: hosting comparison](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/claude-models-hosting-comparison)
- [Microsoft Learn: Claude data, privacy, and security](https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/claude-models/data-privacy)
- [Microsoft Learn: Claude models and responsible-AI considerations](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/claude-models)
- [Microsoft Learn: hosted-agent guardrails](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/add-hosted-agent-guardrails)
- [Microsoft Learn: Claude Consumption Units billing](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/claude-models-billing)
- [Microsoft Learn: partner model regions](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-from-partners)
- [Anthropic: Claude in Microsoft Foundry](https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry)
- [Anthropic: pricing](https://platform.claude.com/docs/en/about-claude/pricing)

# Architecture briefing: Claude on Microsoft Foundry

This document is a customer-facing architecture briefing. It is written to be read without attending the workshop. An architect reviewing a PoC built on this stack should be able to use this document as a starting point for their own review.

This document is accurate as of 2026-08-30. Foundry capabilities change. Verify current behaviour against `docs/compatibility.md` before designing.

---

## The three development paths

When building with Claude on Microsoft Foundry, there are three paths. Choosing the wrong one wastes time.

| Path | What it is | When to choose it |
|------|-----------|------------------|
| **Anthropic Messages API on Foundry** | Direct `POST /anthropic/v1/messages` calls using the Anthropic SDK pointed at the Foundry endpoint. Same SDK as the direct Claude API, different base URL and authentication. | You are porting existing Claude code to Azure, or you need maximum API surface compatibility. |
| **Foundry Responses API** | `POST /openai/v1/responses` on the Foundry endpoint, using Claude models. On 17 December 2026, notebook 34 completed four Sonnet 5.5 agent runs. The standalone response example below is historical. | You are integrating Claude into an existing Foundry or OpenAI SDK workflow, or you need Foundry-native features such as project-level logging. |
| **Claude Agent SDK on Foundry** | The Anthropic Agent SDK, pointed at the Foundry endpoint. Adds multi-turn agent orchestration, bounded working directory, and the maker-checker approval pattern. | You are building an autonomous or semi-autonomous regulated workflow, not a single-turn call. |

Historical response evidence (2026-08-30): the earlier `claude-sonnet-5`
deployment returned status `completed` on the Foundry Responses API. That
observation is not a current 5.5 receipt.

REJECTED: building directly against `api.anthropic.com` for enterprise PoC work, because it bypasses Azure RBAC, Azure networking controls, and the single billing relationship. The direct API requires a static API key, which is a credential-management burden and a leak risk.

REJECTED: using OpenAI models on Foundry for this workshop, because the workshop is specifically about Claude's capabilities (extended thinking, citations, tool use patterns) and the example scenarios are written to surface Claude-specific behaviour. A GPT comparison is a valid separate exercise, not part of this material.

REJECTED: using a key-based credential for the Foundry endpoint, because the reference resource has `disableLocalAuth: true`. The platform rejects API keys. Entra-only is the design, not a workaround.

---

## How to prove which hosting type you are on

Hosting type (Hosted on Azure vs Hosted on Anthropic) determines which features are available and where inference runs. The platform does not surface this as a label in the API response.

The confirmed method: check quota consumption in the Azure portal. Navigate to your subscription, then Quotas, and filter by the model name.

- `AIServices.GlobalStandard.claude-opus-5-5.Azure` - Hosted on Azure
- `AIServices.GlobalStandard.claude-opus-5-5` (without `.Azure` suffix) - Hosted on Anthropic

The deployment's `model.version` gives the same answer (1 = Anthropic-hosted, 2 = Azure-hosted), and `fsi-workshop preflight` reports it. See the capacity section below.

---

## What Claude on Microsoft Foundry gives you that the Claude API alone does not

| Capability | Detail |
|-----------|--------|
| Microsoft Entra ID authentication | No static API key. Access controlled by Azure RBAC. Short-lived tokens from Entra. `disableLocalAuth: true` means the platform enforces this. |
| Azure RBAC | `Cognitive Services User` and similar roles control who can call the endpoint, managed in the same IAM system as the rest of the Azure estate. |
| Azure networking | The provisioning steps mention optionally placing the resource in a virtual network, but **no Claude-specific private-endpoint behaviour is documented anywhere**. Do not assure a customer either way - a serious enterprise PoC needs its own infrastructure spike here. It is a networking question, not a data-residency guarantee. |
| Azure monitoring | Requests can be logged to Log Analytics and Application Insights. Token counts, latency, and error rates are observable with standard Azure tooling. |
| Single billing relationship | Model consumption bills to the Azure subscription. No separate Anthropic account, no separate invoice, no separate payment method. |
| Foundry project and deployment management | Deployments are Azure resources with ARM representation. Managed via Azure portal, Azure CLI, or Bicep/Terraform. |

---

## Current capability differences

The following capabilities are not available on Hosted on Azure in the reference environment, as of 2026-08-30. The compatibility matrix has the full list with evidence dates.

| Capability | Status | Implication |
|-----------|--------|------------|
| Code execution tool | Not available | Labs that depend on code execution must be redesigned for a different tool pattern. |
| Files API | Not available | File uploads must use base64 inline encoding, not file IDs. |
| Agent Skills API | Not available | Multi-agent orchestration via Agent Skills is not available on this hosting type. |
| Programmatic tool calling | Not available | Tools must be defined inline per-request. |
| Message Batches API | Not available | Nightly batch jobs cannot use the Batches API. Alternatives: Azure Batch, sequential calls, or Durable Functions. |
| Web fetch tool | Conflict (matrix status) | Behaviour on this hosting type is inconsistent. Do not depend on it. |
| Claude embeddings | N/A - Anthropic ships no embedding models | Use `text-embedding-3-large` or equivalent on Foundry. |
| Claude model-deployment content filtering | Not available | Microsoft documents that Foundry does not provide built-in content filtering for Claude models at deployment time. Direct model calls require application-layer controls. |
| Foundry hosted-agent guardrails | Preview | A hosted agent can reference an RAI policy that screens agent input and output. This is a separate control and must be configured on the hosted agent. |
| `anthropic-ratelimit-*` response headers | Not present | Rate-limit introspection via response headers is not available. Use the preflight capacity check instead. |
| `temperature`, `top_p` and `top_k` parameters | Removed from `anthropic` 2.x (`TypeError`); HTTP 400 from the platform under both API versions | Use `output_config.effort` instead. Any existing code using these parameters will break. |
| `thinking.type = "enabled"` | Rejected with HTTP 400 | Use `thinking.type = "adaptive"` and `output_config.effort`. |
| Vision / PDF (images) | Partial | Base64 and URL images work. Other document formats and the Files API do not. |
| Web search | Partial | Only `web_search_20250305` tool variant is supported. |

---

## Entra-only authentication: why local auth disabled is a feature

In many API integrations, disabling key-based auth feels like a restriction. In an enterprise context, it is a reduction in attack surface.

With `disableLocalAuth: true`:

- There is no long-lived static secret for an attacker to steal, rotate-lapse, or find in a committed `.env` file.
- Access is controlled by the same identity system (Entra ID) that governs the rest of the Azure estate. Offboarding a user revokes their model access automatically.
- Audit logs of model invocations can be correlated with the Entra identity that made them.
- The credential used by code running in Azure (managed identity) rotates automatically with no human involvement.

The cost is that developers who are used to copying an API key into a config file must learn `DefaultAzureCredential`. This is a one-time learning cost, not an ongoing operational cost.

---

## Capacity reality

Two different things are easy to conflate:

- **Illustrative default.** The published pay-as-you-go default for each 5.x model is 40 requests per minute, 40,000 input tokens per minute and 8,000 output tokens per minute. Quota is subscription-wide per model and version. Use this when a customer has not raised quota.
- **Observed reference allocation.** The workshop's reference deployments reported (queried 2026-12-14, East US 2): `claude-sonnet-5-5` 500 RPM / 500,000 ITPM, `claude-opus-5-5` 157 RPM / 157,000 ITPM and `claude-haiku-5-5` 50 RPM / 50,000 ITPM. OTPM is not in the reported pair. A customer's numbers will differ; read them with preflight (`az cognitiveservices account deployment show --query properties.rateLimits`).

There is little headroom. Any application that needs higher throughput must either:

- Request a quota increase from Microsoft (lead time: days to weeks, outcome not guaranteed).
- Design for the limit (smaller prompts, client-side queuing, retry with exponential back-off).
- Use both deployments in a tiered pattern (fast/cheap path on Sonnet, high-quality path on Opus).

For the workshop specifically: the binding constraint for synchronised class execution is tokens per minute. See the facilitator guide for the class-size arithmetic.

---

## Questions to take to your own review board

Use these as a starting point for an internal architecture or governance review. They are prompts, not a complete checklist.

1. Which hosting type (Hosted on Azure, Hosted on Anthropic) is required to satisfy your data residency obligations? Have you verified the current Microsoft and Anthropic data processing terms for each?
2. What is your content-safety control plan? Direct Claude model calls need application-layer controls. If you use a hosted agent, which Foundry guardrail will you attach and acceptance-test?
3. Which capabilities in the missing-capability list above does your use case depend on? Is there a supported alternative for each?
4. What is your quota ceiling, and does it support your production-bound workload volume? A PoC with 5 users hitting the same endpoint as a production workload of 500 will hit the ceiling without warning.
5. How will you manage model version updates? A Claude version change can change output behaviour in ways that invalidate validation you have already done.
6. What is your human-in-the-loop design? Which decisions made by or informed by the model require human confirmation before they are acted on?
7. What records will you keep of model invocations that informed consequential decisions?

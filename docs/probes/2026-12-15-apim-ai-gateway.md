# APIM llm-token-limit and llm-content-safety over Claude (T9 probe 12)

- **Date:** 2026-12-15 (UTC 07:52)
- **Result:** not probed: no APIM v2 or AI Gateway in the validation environment.
- **Method:** read-only inventory with the Azure CLI on the validation subscription.
  No API Management instance was created, as instructed.

| Check | Observed |
| --- | --- |
| `az apim list` for the subscription | empty list |
| `az resource list`, types containing `ApiManagement` or `gateway` | 0 of 105 resources |
| Foundry account connections (an AI Gateway link would appear here) | no API Management or gateway connection |

What stays unverified, and how to verify it: the Microsoft Learn
[GenAI gateway capabilities](https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities)
and [Unified Model API](https://learn.microsoft.com/azure/api-management/unified-model-api)
pages document `llm-token-limit` and `llm-emit-token-metric` for the Anthropic
Messages route on v2 tiers. A facilitator with an existing APIM v2 (or AI Gateway)
instance can import the Foundry `/anthropic` endpoint as an Anthropic backend,
apply `llm-token-limit` with a small tokens-per-minute value and
`llm-content-safety`, then send one Claude request under the limit and one
over it. Until then the `azure-ai-gateway-claude` row stays documentation-only.

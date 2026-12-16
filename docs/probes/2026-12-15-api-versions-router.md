# anthropic-version 2023-06-01 vs 2026-10-21, direct and through model router (T9 probe 1)

- **Date:** 2026-12-15 (UTC 07:44 for the router calls, 08:33 for the isolated attempt)
- **Result:**
  - **Direct deployment calls: pass** (reused T6 receipt, 2026-12-14). Both
    versions return 200 on Claude Haiku 5.5 and Sonnet 5.5 Hosted on Azure.
  - **Through model router: fail in the validation environment.** Both versions
    return the same HTTP 400 because the resource has no router-eligible Claude
    deployment. An isolated eligible setup could not be created; see below.
- **Scripts:** [`scripts/probes/p01_router_api_versions.py`](../../scripts/probes/p01_router_api_versions.py),
  [`scripts/probes/p01b_router_isolated.py`](../../scripts/probes/p01b_router_isolated.py)
- **Raw receipts:** `.artifacts/t9/p01-router/`, `.artifacts/t9/p01b-router-isolated/` (gitignored)

## Direct path (reused, not re-probed)

[`claude-foundry-2026-12-14.md`](claude-foundry-2026-12-14.md) probe 1 sent the
same one-line request under both `anthropic-version` values and both token
scopes: every combination returned 200 `end_turn` on Haiku 5.5 and Sonnet 5.5
Hosted on Azure. `temperature` returned 400 under both versions with different
messages. Probes 3 and 4 of this task (same day, `2026-10-21`) add further
same-day 200 responses on the direct path.

## Model router, reference resource

`POST https://<your-foundry-resource>.services.ai.azure.com/anthropic/v1/messages`,
Entra token, `max_tokens` 32, prompt "Reply with the single word OK."

| `model` | `anthropic-version` | HTTP | Error |
| --- | --- | --- | --- |
| `auto` | 2023-06-01 | 400 | `DeploymentError`: `Insufficient quota available for instant inference.` |
| `auto` | 2026-10-21 | 400 | same |
| router deployment (version `2025-11-18`, full model pool) | 2023-06-01 | 400 | `invalid_request_error`: `The Messages API requires a model router deployment that includes Anthropic models.` |
| router deployment | 2026-10-21 | 400 | same |

The API version made no difference. Microsoft Learn's
[supported models table](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models)
explains the router error: model router routes only to Claude deployments of
the Anthropic-hosted version (`1`) on Global Standard, and not to the
Azure-hosted version `2` that every Claude 5.5 deployment on this resource uses.
Historical deployment snapshot (2026-12-15): the resource's only version-1
Claude deployment was Sonnet 4.6, which was excluded from the router's model
pool. It is not a workshop model choice.

## Why no eligible deployment was added

Adding a version-1 Claude deployment to the shared resource would change what
its existing full-pool router deployment and Auto route to, for every workload on
that resource, and would move that traffic to Hosted on Anthropic. The probe used
a new, isolated account instead (`<fsiws-router-account>`, AIServices S0,
`eastus2`, Entra only, `purpose=fsi-workshop`). The account was created; both
deployments were rejected:

| Deployment | HTTP | Error |
| --- | --- | --- |
| `fsiws-claude-haiku-5-5-v1` (`claude-haiku-5-5`, version `1`, Global Standard 10) | 400 | `InvalidModelProviderData`: `ModelProviderData is required for Anthropic model deployments but was not provided. Please provide all required fields: industry, organizationName, and countryCode.` |
| `fsiws-model-router` (`model-router` `2025-11-18`, Global Standard 10) | 400 | `InsufficientQuota`: `... 0 quota units are available in Tokens Per Minute (thousands) - Model Router - GlobalStandard. Current usage: 3000 / 3000 quota units.` |

Two prerequisites block a positive router run in this subscription and region:

1. A Hosted on Anthropic Claude deployment needs `modelProviderData` (industry,
   organization name and country). That is an organization attestation to
   Anthropic; the probe did not invent or copy one.
2. The region's Model Router Global Standard quota is fully allocated to the
   existing router deployment.

The isolated account holds no deployments and is recorded in
[cleanup.md](../delivery/cleanup.md). A facilitator who supplies the provider
data and router quota can rerun `p01b_router_isolated.py` against it.

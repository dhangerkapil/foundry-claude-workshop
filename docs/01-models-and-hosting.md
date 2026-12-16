# 01 - Models and hosting

**Lab:** [Notebook 01 - Hosting and capacity probe](../01-messages-api/README.md)
**Read first:** [Workshop overview](README.md)

This is the area that decides everything else. Which hosting type you are on determines which
Claude features exist, where inference runs, which regions you can deploy to, and how much of
this workshop applies to you. Get it wrong and you discover it four labs later, when a feature
returns a 400 that the documentation says should work.

---

## The one thing to understand

Claude on Microsoft Foundry is not one product. There are **two hosting types**, sold through
the same portal, using the same model names, reached through the same SDK:

- **Hosted on Azure** (version 2) - Anthropic-operated software running on **Azure**
  infrastructure. Prompts and completions stay within Azure. Only usage metadata and
  safety-flagged content leave.
- **Hosted on Anthropic** (version 1) - Anthropic-operated software running on **Anthropic**
  infrastructure. Data may be processed outside Azure.

For an enterprise customer, that difference is usually the entire conversation. It is also the
difference that decides whether `code-execution`, the Files API, programmatic tool calling and
the Skills API work at all, because Foundry does not run Anthropic's server-side container.

### Proving which one you are on

The portal label is not authoritative and the API response does not say. The confirmed method
is quota inspection. In the Azure portal, go to your subscription, then Quotas, and filter by
model name:

| Quota pool name | Hosting type |
| --- | --- |
| `AIServices.GlobalStandard.claude-opus-5-5.Azure` | Hosted on Azure |
| `AIServices.GlobalStandard.claude-opus-5-5` | Hosted on Anthropic |

The `.Azure` suffix is the signal. The deployment's model `version` corroborates it: for the
5.5 models, `1` is Hosted on Anthropic and `2` is Hosted on Azure, and `fsi-workshop preflight`
checks it. Version numbering is per model, so quota consumption stays the primary evidence.
Notebook 01 does this against your own subscription.

---

## Authentication: Entra ID everywhere, no API keys

**This workshop ships no API keys and never writes one to disk.** That is a decision, not a
constraint of the platform, though the reference environment enforces it too:
`disableLocalAuth: true` makes the endpoint reject keys outright.

Entra works on all four paths, which is worth stating because the documentation does not make
it obvious:

| Path | How |
| --- | --- |
| Anthropic SDK | `AnthropicFoundry(azure_ad_token_provider=...)` |
| Microsoft Agent Framework | `AnthropicFoundryClient` accepts `azure_ad_token_provider` as a first-class constructor parameter. Confirmed in the client source - the Learn docs and samples show only API keys. |
| Claude Code and the Agent SDK | No token plumbing at all. When neither `ANTHROPIC_FOUNDRY_API_KEY` nor `ANTHROPIC_FOUNDRY_AUTH_TOKEN` is set, it falls through to the Azure SDK default credential chain. |
| Hosted agents | Managed identity. |

The workshop requests the `https://ai.azure.com/.default` scope. The `/anthropic` endpoint also
accepts the older `https://cognitiveservices.azure.com/.default` audience (probed for both API
versions, see [the token-scope probe](probes/2026-12-15-token-scope.md)), which matters because
Claude Code in native Foundry mode requests that audience itself. Either way, the token must be
minted in the resource's tenant.

### Two traps that cost real time

**A stray API key silently wins.** Precedence is `ANTHROPIC_FOUNDRY_AUTH_TOKEN` >
`ANTHROPIC_FOUNDRY_API_KEY` > credential chain. A key left over from an earlier experiment
means your lab *looks* keyless and is not. This is why preflight asserts the **absence** of
both variables rather than just the presence of a working token.

**Entra tokens expire after about an hour.** Capture a token string into a variable at the
start of a workshop and it 401s in the middle of notebooks 14-17. Always pass a *provider*
(`get_bearer_token_provider`), never a static string.

### RBAC: three different jobs, three different roles and scopes

This is the single most common source of "it deployed fine and then returned 500".

| Action | Role | Scope |
| --- | --- | --- |
| Invoke a model | Foundry User (formerly Azure AI User), or Cognitive Services User | **Account** |
| Deploy a model | Contributor or Owner, plus five `Microsoft.MarketplaceOrdering` and `Microsoft.SaaS` actions | Resource group, plus subscription for the Marketplace actions |
| Deploy a hosted agent | Foundry Project Manager | Project |
| Hosted agent **runtime** identity | Foundry User | **Account**, granted after deploy |

Note that the hosted agent runtime needs an **account**-scope data-plane role, not the project
scope you used to deploy it. Missing this produces a bare 500 on invoke, minutes after a
deployment that reported `active`. A related configuration risk is that a resource group often holds
several Cognitive Services accounts, so `az cognitiveservices account list --query "[0].id"`
silently picks the wrong one. Match the account name to the host in your project endpoint.

Expect intermittent 401s for one to three minutes after any RBAC change while the data plane
propagates, and two to five minutes for a new agent identity. This is normal and not worth
debugging.

---

## Regions, quota and eligibility

**Regions are not symmetric.** Azure-hosted covers nine regions; Anthropic-hosted covers
`eastus2` and `swedencentral` only. Claude Data Zone Standard is US-only. There are **no**
Claude rows in the Asia Pacific or Middle East and Africa region tables, and in Europe only
`swedencentral`.

A current Microsoft Learn page on configuring Claude Code says "Claude models are only
available in East US 2 and Sweden Central". That is true for Anthropic-hosted only. Someone
reading it will abandon a perfectly good `westus3` deployment.

**A note on model names before the numbers.** The workshop roles resolve to the Claude 5.5
line-up: `opus` is `claude-opus-5-5`, `sonnet` is `claude-sonnet-5-5`, and `small` is
`claude-haiku-5-5`. All three are GA on both hosting types. You will also see **Claude Fable**
and **Claude Mythos** in the compatibility matrix and in later deep dives. `claude-fable-5-2` is
an Anthropic-hosted preview and `claude-mythos-5-2` a gated research preview; neither is
deployable Hosted on Azure, so in this workshop they appear only as matrix rows and caveats,
never as a model you call. `claude-opus-5-5-fast` is a separate, optional deployment that
Foundry retires on 2027-01-15; no role points at it.

**Quota facts that change your plan:**

- Published pay-as-you-go default for the 5.x models, including Opus, Sonnet and Haiku 5.5:
  40 RPM / 40K ITPM / 8K OTPM.
- Quota is **subscription-wide per model and version**. Opus 5.5, Sonnet 5.5 and Haiku 5.5
  are separate pools, and so are version 1 (Hosted on Anthropic) and version 2 (Hosted on
  Azure) of the same model.
- Enterprise and MCA-E subscriptions get higher published limits. Check the current Learn
  quota table rather than a number copied into a slide.
- **Free Trial is zero across all listed model and deployment-type combinations.** The
  failure is a quota error, not a permission error, which sends people to the wrong page.
- Since 2026-05-07, Global Standard deployments of the same model and version share **one
  pool across all regions** in a subscription. Deploying elsewhere is not extra capacity.
- An individual deployment can expose a different allocation from the published
  default. Preflight reads the deployment's own `rateLimits` values rather than trusting
  the published numbers.
- Every request counts toward RPM. Only **uncached input** counts toward ITPM;
  cache reads do not. Generated output counts toward the separate OTPM limit.
- Anthropic models are the only partner models that support quota-increase requests.
- Maximum 32 deployments per resource.

**Eligibility exclusions specific to Claude:** free trial, student, credit-based
subscriptions, Enterprise accounts in South Korea, and CSP. Separately, a Marketplace-wide
prerequisite blocks Student, Visual Studio Enterprise and Free-credit subscriptions from
purchasing SaaS offers at all. That second rule is where the MSDN-shaped restriction actually
lives, and it bites the same person. Cite both when a customer asks.

---

## Commercial terms and billing

**The first Claude deployment accepts a vendor commercial agreement.** In the portal you
review Marketplace terms, select an industry and choose Agree and Proceed. In IaC, both the
Bicep and Terraform starter kits send a `modelProviderData` block (organization name, country
code, industry) and the resource provider auto-signs the Marketplace offer on your behalf.

That means **running `azd up` accepts a commercial agreement for your organization**, and the
attestation fields must be truthful. This is a procurement fact, not a setup detail, and it is
the strongest argument for an instructor-provisioned lab tenant rather than asking attendees to
use their employer's subscription. (`industry` must be lowercase or the deployment fails with
`AnthropicOrganizationCreationException`.)

**Billing is CCU.** Microsoft documents Claude Consumption Units as the single Foundry billing
dimension for new Claude deployments. Token usage is converted using Anthropic's published
per-model rates, contractual discounts are applied during conversion, and the fixed-price CCU
meter is billed through Azure Marketplace. CCU is metered in arrears, is MACC-eligible, and has
no prepaid credit balance. Azure Cost Management shows one aggregated CCU line; per-model usage
is available in the Foundry portal. See
[Claude Consumption Units billing](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models-billing).

**Teardown holds quota.** Deleting a Foundry account without `--purge` keeps its TPM quota
reserved for up to 48 hours. For a workshop series on one subscription this silently exhausts
the pool, and the next event fails in a way that looks nothing like the cause. Always
`azd down --force --purge`. To reclaim manually:
`az cognitiveservices account list-deleted`, then `az cognitiveservices account purge`.

---

## Current documentation status and validation requirements

Two rows in this area carry **conflicting first-party sources**:

- `claude-code-default-deployments` - a current Learn example uses Opus 4.6 and Sonnet 4.6,
  which the model table makes Anthropic-hosted-only; the official hosted-agent sample pins Opus
  4.7, same problem. **Always export actual deployment names and fail startup if they do not
  resolve.** Do not trust a sample's default model.
- `foundry-base-url-examples` - canonical Claude clients use
  `https://{resource}.services.ai.azure.com/anthropic`, but one Agent Framework example uses
  `/models/anthropic`. Prefer resource configuration over a hand-written base URL.

Three capabilities lack Claude-specific first-party documentation, which is not the same as
unsupported:

- `private-networking` - general Foundry private networking is documented, but the Claude guidance
  does not specify private-endpoint behaviour across both hosting options and endpoint paths.
  Validate the intended topology in an infrastructure spike before making a customer commitment.
- `fine-tuning` and `provisioned-throughput` - no first-party Claude support path is documented.
  Exclude them from the architecture until a support path is published and validated.

---

## Capabilities in this area

<!-- BEGIN GENERATED: capability-table -->
<!-- Regenerate with: python scripts/render_concepts.py
     Source of truth: config/compatibility.yaml -->

**19 tracked capabilities in this area.**

On Hosted on Azure: 7 native, 4 partial, 2 conflicting sources, 4 not documented, 2 missing.

1 of these behave differently depending on hosting type: `claude-opus-5-5-fast`. If your design depends on one of them, confirm your hosting type first - see [Models and hosting](01-models-and-hosting.md).

| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |
| --- | --- | --- | --- | --- |
| `auth-entra-id` | Native | Native | core<br>(taught in the main path) | supported on all four paths; the workshop is Entra-only by decision; /anthropic accepts both the ai.azure.com and cognitiveservices.azure.com audiences (probed) |
| `auth-rbac-roles` | Native | Native | core<br>(taught in the main path) | inference, deployment and hosted-agent actions need different roles and scopes |
| `ccu-billing` | Native | Native | core<br>(taught in the main path) | $0.01 per CCU fixed; MACC-eligible; arrears only |
| `claude-5-5-models` | Native | Native | core<br>(taught in the main path) | Opus, Sonnet and Haiku 5.5 are GA on both hosting types; confirm region/SKU availability and actual model.version. Names use 5-5 in deployment examples. |
| `claude-code-default-deployments` | Conflicting sources | Conflicting sources | core<br>(taught in the main path) | current sample defaults can name models unavailable on the selected hosting version |
| `claude-opus-5-5-fast` | Native | Missing | core<br>(taught in the main path) | **Azure:** Separate GA deployment claude-opus-5-5-fast; retires 2027-01-15. Optional, not the default role. **Anthropic:** This Foundry fast deployment is unavailable; do not confuse it with the direct Anthropic fast-mode API. |
| `fine-tuning` | Not documented | Not documented | excluded<br>(deliberately out of scope) | no Claude fine-tuning path found on any primary source |
| `foundry-base-url-examples` | Conflicting sources | Conflicting sources | gated<br>(has a prerequisite or caveat) | canonical /anthropic base URL versus one /models/anthropic Agent Framework example |
| `inference-geo-parameter` | Missing | Missing | core<br>(taught in the main path) | parameter unsupported; US Data Zone Standard is the deployment-level equivalent |
| `marketplace-terms-attestation` | Native | Native | core<br>(taught in the main path) | first deployment accepts Anthropic commercial terms; IaC can auto-sign |
| `private-networking` | Not documented | Not documented | gated<br>(has a prerequisite or caveat) | generic Foundry networking guidance is not Claude-specific evidence |
| `provisioned-throughput` | Not documented | Not documented | excluded<br>(deliberately out of scope) | only Global Standard and Data Zone Standard are documented |
| `quota-limits` | Partial | Partial | core<br>(taught in the main path) | The 5.x pay-as-you-go default is 40 RPM / 40K ITPM / 8K OTPM; region, hosting version and subscription tier still constrain availability. |
| `rate-limit-headers` | Missing | Missing | core<br>(taught in the main path) | anthropic-ratelimit-* headers not returned |
| `region-availability` | Partial | Partial | core<br>(taught in the main path) | **Azure:** 9 regions **Anthropic:** eastus2 and swedencentral only |
| `sovereign-cloud` | Not documented | Not documented | excluded<br>(deliberately out of scope) | no Claude-specific source |
| `subscription-eligibility` | Partial | Partial | core<br>(taught in the main path) | Paid eligible subscriptions are supported; Enterprise/MCA-E is a cohort-capacity choice, not an eligibility rule |
| `teardown-quota-hold` | Native | Native | core<br>(taught in the main path) | soft-delete holds TPM quota up to 48 hours without --purge |
| `zero-data-retention` | Partial | Partial | core<br>(taught in the main path) | Anthropic-managed subscription setting; eligibility varies by model and feature |

Full evidence, source URLs and verification dates for every row: [the compatibility matrix](compatibility.md).

<!-- END GENERATED: capability-table -->

---

## Industry application

The architecture review board scenario in notebook 01 is not decoration. Every question in it is one
a real bank asks:

- Where does inference run, and can you prove it? (Hosting type, verified by quota pool name.)
- Who can call the model, and how is that controlled? (Entra, RBAC at account scope.)
- What leaves our tenant? (Usage metadata and safety-flagged content on Azure hosting.)
- What is the residency story? (Data Zone Standard, US-only, 1.1x price multiplier.)
- What happens when we turn it off? (Soft-delete holds quota for 48 hours.)

The deliverable is a hosting and SDK decision record - a document with the choice, the
constraint that drove it, and the alternatives rejected. That is the artefact a review board
actually wants, and it is more useful than a working notebook.

---

## Notebooks that exercise this

<!-- BEGIN GENERATED: notebooks -->
<!-- Regenerate with: python scripts/render_concepts.py
     Sources: config/lab-catalog.yaml + each notebook's own H1 -->

**Architecture and hosting** - 20 min, 1 notebook(s). Example scenario: Bank architecture review board.

| Notebook | What it covers |
| --- | --- |
| [`01-hosting-and-capacity-probe.ipynb`](../01-messages-api/01-hosting-and-capacity-probe.ipynb) | Which Claude am I actually running, and what does it cost me? |

**Total: 1 notebook(s), about 20 minutes.** Run them in order; each assumes the previous one's setup.

<!-- END GENERATED: notebooks -->

## Running this in practice

Carried over from the per-module lab guides. These are the details a facilitator and a risk reviewer ask for: what it costs, what data it touches, where you can safely stop, and whether you actually understood it.

### Prerequisites and cost ceiling

00-setup complete. **Cost ceiling: $0.00 per learner.** This lab makes only
control-plane calls, which are not billed as inference.

### Data classification

No data. No inference calls.

### Minimum live path and safe stop point

**Required.** Later labs assume you know your hosting version.

**Safe stop point:** after Step 3. Steps 4 and 5 are analysis you can complete
after the session, and the template is designed to be filled in offline.

### Knowledge check

1. Your colleague says "we are on Foundry, so the Files API will work". What
   single command settles the argument, and what does its output mean?
2. Why is the SDK choice cheaper to reverse than the hosting choice?
3. Give a regulated workload where the Microsoft Agent Framework's prerelease status
   is an acceptable risk, and one where it is not. Justify both.
4. A reviewer asks "where does our data go?". What can you assert from evidence,
   and what must you escalate?

### Stretch challenge

Extend `src/fsi_workshop/architecture_probe.py` (the probe notebook 01 runs) to emit the
decision record as a filled-in
Markdown file rather than a template, pulling the resource name, region, hosting
version, deployment list and capacity numbers directly from the live environment.
Keep the judgement sections empty - a decision record with pre-filled judgement
is not a decision record.

### Accessibility notes

- The probe prints status words (`MATCH`, `MISMATCH`, `OK`, `OVER`) rather than
  relying on colour.
- The decision-record template is plain Markdown and works in any editor.
- The comparison table in Step 4 has a header row and is readable linearly.

## Sources

Every claim above is a row in [`config/compatibility.yaml`](../config/compatibility.yaml)
with its own source URLs, evidence quote and verification date. Read
[the compatibility matrix](compatibility.md) for the full citation set.

Deeper background: [architecture briefing](facilitator/architecture-briefing.md) and
[authentication design](authentication.md).

**Next:** [02 - The Messages API](02-messages-api.md)

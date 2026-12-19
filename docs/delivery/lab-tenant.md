# Lab tenant - secure enterprise delivery model

| Field | Value |
| --- | --- |
| Status | Accepted delivery design, incorporated into the canonical plan on 2026-08-30. |
| Solves | Attendee self-provisioning is not executable in a managed enterprise environment |
| Evidence | All constraints below are byte-verified; see `config/compatibility.yaml` |
| Last verified | 2026-09-03 |
| Owner | kapil-dhanger |

## 1. Why facilitator provisioning is the default

Both planning documents assume attendees run `azd up` against their own subscription. Four verified facts make that unworkable for the stated audience of banks and insurers.

**Running `azd up` accepts a vendor commercial agreement.** The official starter kit's Bicep and Terraform both send a `modelProviderData` block carrying `organizationName`, `countryCode` and `industry`, and the Cognitive Services resource provider uses it to *"auto-sign the Azure Marketplace offer for Anthropic Claude on your behalf - no manual click-through."* The attestation fields must be truthful. No bank permits thirty engineers to execute a supplier agreement from a laptop, and procurement will not treat "it was a workshop" as mitigation.

**The permissions required are ones banks deliberately withhold.** Deploying a Claude model needs Contributor or Owner on the resource group *plus* five specific `Microsoft.MarketplaceOrdering` and `Microsoft.SaaS` actions at subscription scope. Marketplace purchase rights are among the first things a cloud governance team removes from developer subscriptions.

**Many subscriptions an attendee can reach are ineligible or unsuitable.** Pay-as-you-go is supported, but its default quota is too small for the thirty-person concurrent profile below. Excluded categories include free trial, student, credit-based subscriptions, CSP, and Enterprise accounts in South Korea; Marketplace-wide purchase restrictions can exclude other benefit subscriptions. Check the current offer and quota rather than assuming an MSDN/Visual Studio benefit can purchase it.

**Quota makes per-attendee subscriptions worse, not better, unless they are Enterprise.** The published default for Opus, Sonnet and Haiku 5.5 is 40 RPM per model and version; preflight must verify the actual allocation. Across thirty people that is one request each per forty-five seconds. Free trial is zero across all listed model and deployment-type combinations, which fails as a *quota* error rather than a permissions error - a diagnostic that will consume an hour of a facilitator's morning.

The conclusion is not that self-provisioning should be discouraged. It is that
**it cannot be the default path**. The workshop therefore uses a
facilitator-provisioned shared environment.

## 2. The model

One workshop-owned Azure subscription with sufficient quota. One Foundry resource per cohort by default, with optional additional resources for blast-radius isolation rather than capacity. A shared set of model deployments. Learners receive scoped RBAC on an existing resource and never provision anything.

```
Workshop subscription  (Enterprise/MCA-E recommended for a 30-person cohort, or separately approved equivalent quota)
|
|-- Marketplace offer "Claude Platform on Foundry"  <- accepted ONCE, by the owner
|
|-- rg-workshop-shared
|   `-- Foundry resource  fnd-workshop-01          <- default whole-cohort resource
|       |-- deployment  claude-opus-5-5     (Global Standard, Hosted on Azure)
|       |-- deployment  claude-sonnet-5-5   (Global Standard, Hosted on Azure)
|       |-- deployment  claude-haiku-5-5    (Global Standard, Hosted on Azure)
|       `-- deployment  <5.5 model, Hosted on Anthropic>               <- extension labs only
|
|-- rg-workshop-pod2 -> fnd-workshop-02            <- optional isolation boundary
|-- rg-workshop-pod3 -> fnd-workshop-03            <- optional isolation boundary
|
`-- Entra group  workshop-learners
        `-- Foundry User  @ account scope on each fnd-workshop-NN
```

Learners get an Entra group membership and a `.env` file. That is the entire onboarding.

### Why deployments are shared rather than per-learner

This is the counterintuitive part, and it follows directly from a verified fact: **since 2026-05-07, all Global Standard deployments of the same model and version in a subscription draw from one shared quota pool across all regions.**

So a per-learner deployment buys nothing. Thirty deployments of
`claude-sonnet-5-5` share the same subscription-level RPM, ITPM, and OTPM pools as
one. They add thirty objects to manage, consume the 32-deployments-per-resource
cap immediately, and multiply teardown risk. Per-learner deployments are pure
cost.

The same fact kills the intuitive quota mitigation. Deploying into a second region does **not** add capacity. Only a second *subscription* does.

## 3. Sizing

Size the current 5.5 deployments from the RPM, ITPM and OTPM returned by
preflight and the approved subscription allocation. The current pay-as-you-go
default is 40 RPM, 40K ITPM and 8K OTPM per model and version. Historical tier
figures below are retained for the original design's provenance, not as a
current capacity reservation.

### Historical sizing table (2026-09-03 verification)

| Tier | Opus 5 / 4.8 and Sonnet 5 | Sonnet 4.6 / 4.5 and Haiku 4.5 | Fable 5 / 5.1 |
| --- | --- | --- | --- |
| Enterprise & MCA-E | 10,000 RPM · 10M ITPM · 2M OTPM | 10,000 RPM · 10M ITPM · 2M OTPM | 4,000 RPM · 4M ITPM · 800K OTPM |
| Pay-as-you-go | 40 RPM · 40K ITPM · 8K OTPM | 80 RPM · 80K ITPM · 16K OTPM | 0 |
| Free Trial | 0 | 0 | 0 |

### Current cohort sizing

**For the stated thirty-person simultaneous profile, Enterprise/MCA-E quota or an approved equivalent increase is mandatory.** Pay-as-you-go is a supported subscription type, so do not call it platform-ineligible; it is operationally insufficient here. At 40 RPM, 40,000 ITPM, and 8,000 OTPM, a synchronized structured-extraction exercise exceeds all three limits.

On Enterprise the picture inverts and is comfortable. Peak load is the moment everyone runs the same cell:

| Quantity | Basis | Peak |
| --- | --- | --- |
| Concurrent calls | 30 learners × 1 in flight | 30 |
| Request rate | 30 calls in a 20-second window | ~90 RPM vs 10,000 available |
| Input rate | 30 × 5,000 tokens in 20 seconds, normalized per minute | 450K ITPM vs 10M available |
| Output rate | 30 × 1,500 tokens in 20 seconds, normalized per minute | 135K OTPM vs 2M available |

The request, input, and output loads use about 0.9%, 4.5%, and 6.8% of the
Enterprise Opus-tier limits respectively. Output tokens are the binding
constraint. This leaves substantial quota headroom, but additional synchronized
cohorts must still be included in the capacity calculation rather than assumed
safe.

Two sizing rules that follow:

- **Pods are for blast radius and the 32-deployment cap, not for quota.** One resource comfortably serves a whole cohort. Split into pods of ten to twelve only if you want a failed teardown or a misconfigured deployment to affect fewer people, or if a single delivery exceeds what one resource should hold.
- **To genuinely add capacity, add quota or a subscription.** Recompute RPM,
  ITPM, and OTPM from measured lab traces for every delivery; practical class
  size will usually be constrained by facilitation, venue networking, and
  identity setup before the current Enterprise quota-only ceiling.

Route high-volume exercises to `claude-haiku-5-5` (the `small` role). The three
5.5 models share the same default quota tier (40 RPM, 40,000 ITPM, 8,000 OTPM per
model and version), so Haiku 5.5 buys price, not headroom: $0.10/$0.50 per million
tokens against $2/$10 for Sonnet 5.5 and $4/$20 for Opus 5.5 (see
[cost-model.md](cost-model.md), including the Haiku 5.5 long-context tier above
100K prompt tokens). The minimum cacheable prompt is 512 tokens on all three 5.5
models, so one caching lab design works across them; a prompt below 512 tokens
silently does not cache and returns no error.

## 4. Deployment budget

Maximum is 32 deployments per Foundry resource. The workshop needs four:

| Deployment | Hosting | Purpose |
| --- | --- | --- |
| `claude-opus-5-5` | Azure | Reasoning-heavy labs; the effort and thinking lab (role `opus`) |
| `claude-sonnet-5-5` | Azure | Default for most labs at $2/$10 (role `sonnet`) |
| `claude-haiku-5-5` | Azure | High-volume exercises, background tasks, cost comparison (role `small`) |
| a 5.5 model on **Hosted on Anthropic** | **Anthropic** | Extension labs only - the only way to reach code execution, Agent Skills, programmatic tool calling and the Files API |

The fourth is the important one and it is a teaching device as much as a resource. Four capabilities are unavailable on Hosted on Azure and return `400 Bad Request` by design. Having both hosting options deployed side by side lets a learner run the same request against both and watch it fail on one - which teaches the hosting trade-off far better than a slide does.

Keep deployment names identical to model IDs. Custom names are permitted and cannot be changed after creation, and every divergence becomes a `.env` mismatch to debug in the room.

## 5. RBAC

Three distinct grants that are easy to conflate. Only the first is needed by learners.

| Who | Role | Scope | When |
| --- | --- | --- | --- |
| Learners (via Entra group) | **Foundry User** or Cognitive Services User | Foundry **account** | Pre-provisioned |
| Workshop owner | Contributor or Owner, plus `Microsoft.MarketplaceOrdering/*` and `Microsoft.SaaS/*` | Resource group + subscription | Setup only |
| **Hosted agent runtime identity** | **Foundry User** | Foundry **account** | **After `azd deploy`, manually** |

The third is the hosted-agent path's (notebook 36) most likely failure and deserves its own callout. Foundry authorises at two levels - project scope governs agent orchestration, account scope governs model inference. `azd deploy` grants only project scope. Without the account-scope grant the agent starts cleanly and then returns `401 Unauthorized` on its first model call, which reads as a code bug and is not one.

The audited hosted-agent sample pinned an older Hosted-on-Anthropic-only
model in `ANTHROPIC_MODEL`; its exact name remains in the dated compatibility
evidence. The workshop's Hosted-on-Azure path must override it with an actually deployed model, verify the deployment before packaging, and then grant the runtime identity below. Inside the hosted container, the sample derives `ANTHROPIC_FOUNDRY_BASE_URL` from the injected `FOUNDRY_PROJECT_ENDPOINT`; learners must not set a second base URL there.

```bash
# 1. get the agent's runtime identity
azd ai agent show          # -> instance_identity.principal_id

# 2. grant at ACCOUNT scope, not project scope
az role assignment create \
  --assignee-object-id <PRINCIPAL_ID> \
  --assignee-principal-type ServicePrincipal \
  --role "Foundry User" \
  --scope /subscriptions/<SUB>/resourceGroups/<RG>/providers/Microsoft.CognitiveServices/accounts/<ACCOUNT>

# 3. verify BOTH assignments appear
az role assignment list --assignee-object-id <PRINCIPAL_ID> --all -o table
```

Allow two to five minutes for propagation. Expect intermittent 401s for one to three minutes after any RBAC change - that is normal and is not a broken lab.

Two related traps. The official starter kit's `ASSIGN_RBAC` defaults to **`false`**, so a kit-based setup that skips it leaves every learner on `403 Forbidden`. And the role family was recently renamed - Azure AI User became **Foundry User** - with both names still visible in places while the rename rolls out.

## 6. Region

Choose from the nine regions carrying Azure-hosted (version 2) models: `centralus`, `eastus`, `eastus2`, `northcentralus`, `southcentralus`, `westcentralus`, `westus`, `westus3`, `swedencentral`.

If the workshop uses the Hosted-on-Anthropic extension deployment, the resource must be in **`eastus2` or `swedencentral`** - the only two regions carrying version 1 models. That constraint dominates, so default to `eastus2` for US delivery and `swedencentral` for Europe.

Two facts to state explicitly in the joining instructions, because attendees will ask and the answer is not what they hope: **Sweden Central is the only European region**, and there is **no Asia Pacific or Middle East and Africa availability for Claude at all**. Claude Data Zone Standard, the residency-constrained option, is US-only and carries a **1.1x price multiplier**.

Warn facilitators that Microsoft's own *Configure Claude Code* page still states *"Claude models are only available in East US 2 and Sweden Central."* That is true only for Anthropic-hosted deployments and is stale for everything else. A learner who reads it will wrongly abandon a working `westus3` deployment.

## 7. Timeline

| When | Action | Fails if skipped |
| --- | --- | --- |
| T−15 business days | Confirm subscription eligibility and that approved quota meets the measured cohort profile; Enterprise/MCA-E is the default for 30 synchronized learners | The event throttles or cannot purchase the offer |
| T−15 | Request quota increase if the cohort exceeds the sizing in §3 | Approvals are not same-day. Anthropic models are the **only** partner models that accept increase requests - use it |
| T−10 | Owner accepts the Marketplace offer once; create resource and the four deployments | Learners cannot deploy and must not be asked to |
| T−10 | Create the Entra group; assign Foundry User at account scope | `403 Forbidden` for everyone |
| T−5 | Run the full preflight from a clean learner profile | Every environment defect surfaces in the room instead |
| T−5 | Confirm quota shows non-zero for every deployment | Zero quota fails as a quota error and looks like a permissions error |
| T−2 | Issue `.env` files and group invitations | Onboarding consumes lab time |
| T−2 | Verify the hosted-agent sample runs end to end with an Azure-hosted model override and the runtime identity's account-scope grant | Notebook 36 fails live |
| T+0 | Deliver | |
| T+0, end | `azd down --force --purge` for anything learners created | **TPM quota stays reserved up to 48 hours**, and the next delivery fails |
| T+1 | Confirm no soft-deleted accounts remain | Same |

Teardown is the step most likely to be skipped and the one with the longest shadow. A deleted Foundry account *"continues to count against your per-model quota for up to 48 hours."* Two deliveries in the same week on one subscription is exactly the pattern that hits it. Verify with `az cognitiveservices account list-deleted -o table` and force it with `az cognitiveservices account purge`.

## 8. What the learner receives

A `.env` file and nothing else to configure:

```bash
ANTHROPIC_FOUNDRY_RESOURCE=fnd-workshop-01     # bare NAME, never a URL
# ANTHROPIC_FOUNDRY_BASE_URL=                  # mutually exclusive with the above; setting both errors

ANTHROPIC_DEFAULT_OPUS_MODEL=claude-opus-5-5
ANTHROPIC_DEFAULT_SONNET_MODEL=claude-sonnet-5-5
ANTHROPIC_DEFAULT_HAIKU_MODEL=claude-haiku-5-5
ANTHROPIC_CHAT_MODEL=claude-sonnet-5-5

CLAUDE_CODE_USE_FOUNDRY=1
CLAUDE_AGENT_MAX_TURNS=12
CLAUDE_AGENT_MAX_BUDGET_USD=1.00
```

No API key - executable labs are Entra-only on every path; see [`docs/authentication.md`](../authentication.md). Authentication is `az login` plus the Entra group membership, and every SDK acquires tokens through `DefaultAzureCredential`. Use `get_bearer_token_provider` rather than a captured token string - Entra tokens expire after about an hour, so a long-lived client built on a static token will 401 mid-morning in a 7.5-hour day.

**Preflight must assert that `ANTHROPIC_FOUNDRY_API_KEY` and `ANTHROPIC_FOUNDRY_AUTH_TOKEN` are unset**, in the environment and in every `.env` on the path. Credential precedence puts both ahead of the credential chain, so a learner carrying a stray key from an earlier experiment silently authenticates with it. The lab passes, the keyless lesson is not learned, and nothing warns. This is a failure of a check that does not exist rather than of one that fired.

Pin all three `ANTHROPIC_DEFAULT_*_MODEL` variables even though only one is used at a time. Unpinned aliases resolve to versions that may not exist in the deployment, and on Foundry the Claude Code background-task model falls back to the **primary** model rather than Haiku when the Haiku variable is unset - silently expensive.

## 9. Residual risks

**A customer may require their own tenant.** Some banks will not let a workshop run outside their boundary. That is a legitimate constraint and the answer is a customer-provisioned variant of this same design: the customer's cloud team performs §7's T−10 steps under their own change process, and learners still receive only group membership and a `.env`. The design does not change; the operator does. Budget three to four weeks for their change process rather than ten days.

**The hosted-agent notebook (36) needs more than Foundry User.** Hosted-agent deployment requires Foundry Project Manager at project scope. If learners are to deploy their own agents, that grant is additional. The cheaper alternative is to demonstrate notebook 36 from the instructor resource and have learners run the container locally against the shared deployments - which also sidesteps the two-scope RBAC step entirely.

**Facilitator ratio, not tenancy, is the next bottleneck.** Hands-on cloud labs need roughly one helper per eight to ten attendees. This design removes provisioning failures, which is the largest single source of facilitator load, but a thirty-person room still needs three or four people and the current plan names one.

**Cost is now predictable, and should be published.** With CCU fixed at $0.01 and per-model rates known, a per-learner ceiling is computable rather than estimated. Compute it from the §3 peak figures against the §4 model mix, publish it in `docs/delivery/cost-model.md`, and set an Azure budget with an action-group alert at that number before the event rather than after it.

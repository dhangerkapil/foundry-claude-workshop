# Authentication - Microsoft Entra ID only

| Field | Value |
| --- | --- |
| Decision | **All executable workshop paths authenticate with Microsoft Entra ID. API-key authentication is documented for comparison but no key is distributed, stored, or required.** |
| Status | Accepted 2026-08-30 |
| Supersedes | The blueprint's API-key fallback for the Python Agent Framework path, and its Phase 0 identity spike |
| Evidence | Byte-verified against all four SDK surfaces on 2026-08-30, including client source code |
| Owner | kapil-dhanger |

## The decision

Every executable path uses Entra ID. Locally that means `az login` and the Azure default credential chain; in hosted workloads it means managed identity. No lab, `.env.example`, notebook, or CI job assigns an `ANTHROPIC_FOUNDRY_API_KEY`. Reference documentation still explains that Foundry supports key authentication so learners can recognize upstream examples.

For an enterprise audience this is not a stylistic preference. A workshop that hands out shared API keys teaches a pattern the customer's own security review would reject, and it undermines the credibility of every governance lesson that follows.

## Python Agent Framework Entra support

Earlier planning treated Python Agent Framework Entra support as unresolved because the Python
sample documented API-key variables while the identity example appeared only in .NET.

**Source inspection confirms Entra on the Python path as a first-class constructor parameter.**
From `agent_framework_anthropic/_foundry_client.py`:

```python
AnthropicFoundryAzureADTokenProvider = Callable[[], str | Awaitable[str]]

class AnthropicFoundryClient(...):
    def __init__(
        self,
        *,
        model: str | None = None,
        resource: str | None = None,
        api_key: str | None = None,
        azure_ad_token_provider: AnthropicFoundryAzureADTokenProvider | None = None,
        ...
```

It is passed straight through to `AsyncAnthropicFoundry`. The parameter accepts a sync or async callable, so `azure.identity.get_bearer_token_provider` works directly.

The documentation sample does not expose this constructor path. The workshop therefore uses
the supported token-provider parameter and does not carry an API-key fallback.

## The four paths

All four verified. Scope is `https://ai.azure.com/.default` everywhere - there is no scope divergence between Microsoft and Anthropic sources, contrary to an earlier suspicion.

The workshop code follows this: `fsi_workshop.auth.FOUNDRY_SCOPE` is `https://ai.azure.com/.default` and is the default for `token_provider()`, `build_client()` and the hosted Messages API container. A live probe on 2026-12-14 against Claude 5.5 Hosted on Azure ([`docs/probes/claude-foundry-2026-12-14.md`](probes/claude-foundry-2026-12-14.md)) showed that Foundry also still accepts the older `https://cognitiveservices.azure.com/.default` for inference, so that audience stays available as `COGNITIVE_SERVICES_SCOPE` for a resource that needs it. New code uses the Foundry audience.

**Pin the tenant.** `AzureCliCredential` mints tokens in the Azure CLI's *default* tenant. If that is not the Foundry resource's tenant, the first call fails with `400 Token tenant ... does not match resource tenant`. The workshop credential reads `AZURE_TENANT_ID` from `.env` and passes it to the CLI credential, so set it.

On slow or busy machines, raise `WORKSHOP_AZURE_CLI_TIMEOUT` (integer 10-600 seconds, default 180), then restart the notebook kernel to rebuild the cached credential.

### 1. Anthropic SDK - `AnthropicFoundry`

```python
from anthropic import AnthropicFoundry
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

client = AnthropicFoundry(
    resource="fnd-workshop-01",                    # bare NAME, not a URL
    azure_ad_token_provider=get_bearer_token_provider(
        DefaultAzureCredential(), "https://ai.azure.com/.default"
    ),
)
```

### 2. Agent Framework - `AnthropicFoundryClient`

```python
from agent_framework.foundry import AnthropicFoundryClient
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

client = AnthropicFoundryClient(
    model="claude-sonnet-5-5",                     # your deployment name (5.5 line-up)
    resource="fnd-workshop-01",
    azure_ad_token_provider=get_bearer_token_provider(
        DefaultAzureCredential(), "https://ai.azure.com/.default"
    ),
)
```

This is the pattern the official sample describes in comments but does not instantiate. The current sample import is `from agent_framework.foundry import AnthropicFoundryClient`; the separate `ClaudeAgent` wrapper is imported from `agent_framework.anthropic`, not `agent_framework.claude`. Contribute a complete Entra example upstream.

### 3. Claude Code and the Claude Agent SDK

No token plumbing at all. Set the resource, leave both credential variables unset, and the CLI falls through to the Azure default credential chain:

```bash
export CLAUDE_CODE_USE_FOUNDRY=1
export ANTHROPIC_FOUNDRY_RESOURCE=fnd-workshop-01
# deliberately unset: ANTHROPIC_FOUNDRY_API_KEY, ANTHROPIC_FOUNDRY_AUTH_TOKEN
az login
```

Verbatim from the docs: *"When neither `ANTHROPIC_FOUNDRY_API_KEY` nor `ANTHROPIC_FOUNDRY_AUTH_TOKEN` is set, Claude Code automatically uses the Azure SDK default credential chain."* Verify with `/status`, which should report `Microsoft Foundry`.

### 4. Foundry hosted agents

Managed identity via `DefaultAzureCredential`, with no secret material in the container. This path carries the two-scope RBAC requirement documented in [`docs/delivery/lab-tenant.md`](delivery/lab-tenant.md#5-rbac): `azd deploy` grants `Foundry User` at project scope, and the **account-scope** grant must be applied manually to the agent's runtime principal or every model call returns `401`.

## The hazard this creates

Choosing Entra everywhere introduces one failure mode that is worse than the problem it solves, because it is silent.

**Credential precedence means a stray environment variable wins.** The documented order is `ANTHROPIC_FOUNDRY_AUTH_TOKEN` -> `ANTHROPIC_FOUNDRY_API_KEY` -> default credential chain. A learner who set an API key during an earlier experiment, or who copied a `.env` from an upstream sample, will silently authenticate with that key. Everything works. Nothing warns. The lab appears to demonstrate keyless authentication while doing the opposite, and the learner leaves believing they configured something they did not.

The Agent Framework client has the same shape: `api_key` is resolved from `ANTHROPIC_FOUNDRY_API_KEY` through its settings loader and passed to the underlying client alongside the token provider.

**Preflight must therefore assert absence, not just presence.** Three checks:

1. `ANTHROPIC_FOUNDRY_API_KEY` is unset in the environment and absent from every `.env` file on the path. Fail loudly if found.
2. `ANTHROPIC_FOUNDRY_AUTH_TOKEN` is unset. A static bearer token is the wrong tool here regardless of posture - see below.
3. A token can actually be acquired for `https://ai.azure.com/.default`, and a smoke call succeeds. The smoke call also reports which `anthropic-version` the endpoint accepted (`2026-10-21` by default on anthropic 2.x); on a 400 it retries once with `2023-06-01` and, if that works, tells you to set `foundry.anthropic_version` in `config/models.yaml`.

CI already scans for secrets; extend it to fail on non-empty assignments, key-shaped values, or fixture files that would cause either credential variable to win. The variable names themselves must remain legal in documentation and negative preflight tests.

**Never use a static bearer token in a workshop.** Entra tokens expire after about an hour. `ANTHROPIC_FOUNDRY_AUTH_TOKEN`, and equally an `auth_token="..."` string passed to an SDK, produces a `401` roughly an hour into a 7.5-hour day - in the middle of a lab, with an error that reads like a permissions problem rather than an expiry. Always use a token *provider*, which refreshes per request. This is the single most likely mid-morning failure in the whole workshop.

## Roles

| Action | Role | Scope |
| --- | --- | --- |
| Invoke a model | **Foundry User** (formerly Azure AI User) or Cognitive Services User | Foundry account |
| Deploy a model | Contributor or Owner, plus `Microsoft.MarketplaceOrdering/*` and `Microsoft.SaaS/*` | Resource group + subscription |
| Deploy a hosted agent | Foundry Project Manager | Project |
| Hosted agent runtime identity | **Foundry User** | Foundry **account** - not project |

A least-privilege custom role for inference is documented, if a customer wants tighter than `Foundry User`:

```json
{ "permissions": [ { "dataActions": [ "Microsoft.CognitiveServices/accounts/providers/*" ] } ] }
```

Two naming notes. The role family was renamed - `Azure AI User` became `Foundry User` - and both names remain visible while the rename rolls out; Anthropic's own Claude Code page still says `Azure AI User`. The workshop uses **Entra ID only** on all current 5.5 deployments, independent
of whether a model family also supports other authentication methods.

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Failed to get token from azureADTokenProvider: ChainedTokenCredential authentication failed` | No credential in the chain | `az login`, or configure managed identity |
| `401` about an hour in | Static token expired | Use a token provider, not a captured string |
| `401` immediately after deploy or an RBAC change | Data-plane propagation | Wait 1–3 minutes; 2–5 for a new agent identity |
| `403 Forbidden` | Missing inference role | Grant `Foundry User` at **account** scope |
| Hosted agent 401s on its first model call, project role looks correct | Account-scope grant missing | See the lab-tenant RBAC section |
| Keyless lab "works" but shouldn't | A stray `ANTHROPIC_FOUNDRY_API_KEY` is winning on precedence | Assert absence in preflight |

## Consequences

Closing this decision removes an exception the blueprint reserved effort for, and simplifies four things at once: `.env.example` loses its key placeholders entirely, the lab-tenant model needs no key distribution or rotation, the threat model drops "secret exposure through a shared workshop key", and every lab can state the same auth story rather than branching by path.

One upstream divergence to disclose to learners rather than hide: the official Agent Framework Foundry samples are API-key based, and the official `Azure-Samples/claude` starter kit is Entra-only. Learners who go exploring will meet both. Say which one this workshop follows and why - and note that the starter kit's `ASSIGN_RBAC` flag defaults to `false`, so a kit-based setup that skips it leaves everyone on `403`.

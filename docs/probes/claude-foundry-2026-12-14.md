# Claude on the reference Foundry account: deployments, quota, API version and token scope (T6 probe)

- **Date:** 2026-12-14 (UTC 2026-12-15 03:30-04:00)
- **Who:** claude (AgentBus task T6), read-only except one additive deployment (below)
- **Subscription / tenant:** the workshop's non-production reference subscription (IDs kept in the private local receipt `.artifacts/t6/`, not committed)
- **Account:** `<your-foundry-resource>` (AIServices, S0, eastus2), default project `<project>`
- **Scripts:** `.artifacts/t6/probe.py` (raw HTTP) and `.artifacts/t6/sdk_probe.py` (SDK); both local and gitignored. Each call sent `max_tokens=16` and a one-line prompt.

## Resource group: a correction to the brief

The Foundry account lives in a different resource group from the one first named in the brief (override O3 and the plan): `az cognitiveservices account deployment list -g <brief-rg> …` returns `ResourceGroupNotFound`, and `az cognitiveservices account list` shows the account in `<resource-group>`, `eastus2`. Everything below uses `<resource-group>`.

The project name was transposed in the brief: `GET …/accounts/<your-foundry-resource>/projects` lists the workshop's default project `<project>` (endpoint `https://<your-foundry-resource>.services.ai.azure.com/api/projects/<project>`) and one project that belongs to an unrelated workload, which this workshop never uses.

## Account posture

| Property | Value |
|---|---|
| `disableLocalAuth` | `true` (keys rejected; Entra only) |
| `publicNetworkAccess` | `Enabled` |
| Anthropic endpoint | `https://<your-foundry-resource>.services.ai.azure.com/anthropic` |

## Historical deployment snapshot (2026-12-14)

Read using `az cognitiveservices account deployment list`. Older deployments
are recorded for inventory provenance and are outside the workshop model policy.

`model.version` is the hosting type: `1` = Hosted on Anthropic, `2` = Hosted on Azure.

| Deployment | Model | Version (hosting) | SKU | Capacity |
|---|---|---|---|---|
| `claude-opus-5-5` | claude-opus-5-5 | 2 (Azure) | GlobalStandard | 157 (157 RPM / 157,000 TPM) |
| `claude-opus-5-5-dz` | claude-opus-5-5 | 2 (Azure) | DataZoneStandard | 52 |
| `claude-sonnet-5-5` | claude-sonnet-5-5 | 2 (Azure) | GlobalStandard | 500 (500 RPM / 500,000 TPM) |
| `fsiws-claude-haiku-5-5` | claude-haiku-5-5 | 2 (Azure) | GlobalStandard | 50 (**created by T6**, see below) |
| `claude-opus-5` | claude-opus-5 | 2 (Azure) | GlobalStandard | 157 |
| `claude-sonnet-5` | claude-sonnet-5 | 2 (Azure) | GlobalStandard | 500 |
| `claude-sonnet-4-6` | claude-sonnet-4-6 | 1 (Anthropic) | GlobalStandard | 80 |

Before T6 there was **no Haiku 5.5 deployment**. Non-Claude deployments relevant to later labs: `text-embedding-3-large`, `model-router`, `gpt-6-*` and two Decision-model deployments.

### Created: `fsiws-claude-haiku-5-5`

- ARM `PUT …/accounts/<your-foundry-resource>/deployments/fsiws-claude-haiku-5-5?api-version=2025-06-01`, body `sku GlobalStandard capacity 50`, `model Anthropic/claude-haiku-5-5/2`, `tags.purpose=fsi-workshop`. (`az cognitiveservices account deployment create` has no `--tags`.)
- Result `Succeeded`; `rateLimits`: 50 requests / 60 s, 50,000 tokens / 60 s.
- Undo: `az cognitiveservices account deployment delete -g <resource-group> -n <your-foundry-resource> --deployment-name fsiws-claude-haiku-5-5 --subscription <subscription-id>`.

## Historical quota snapshot (2026-12-14, before the Haiku deployment)

Read using `az cognitiveservices usage list -l eastus2`.

| Quota row | Used | Limit |
|---|---|---|
| `GlobalStandard.claude-opus-5-5.Azure` | 157 | 157 |
| `DataZoneStandard.claude-opus-5-5.Azure` | 52 | 52 |
| `GlobalStandard.claude-opus-5-5-fast.Azure` | 0 | 63 |
| `GlobalStandard.claude-sonnet-5-5.Azure` | 500 | 500 |
| `DataZoneStandard.claude-sonnet-5-5.Azure` | 0 | 167 |
| `GlobalStandard.claude-haiku-5-5.Azure` | 0 | 315 |
| `DataZoneStandard.claude-haiku-5-5.Azure` | 0 | 105 |
| `GlobalStandard.claude-fable-5-2` | 0 | 500 |

Opus 5.5 and Sonnet 5.5 Global Standard quota is fully allocated to existing deployments; Haiku 5.5 had full headroom. The model catalog in eastus2 offers `claude-haiku-5-5` and `claude-sonnet-5-5` as version 1 (GlobalStandard) and version 2 (GlobalStandard, DataZoneStandard); `claude-fable-5-2` is version 1 only.

## Probe 1: token scope × `anthropic-version` × `temperature` (raw HTTP)

`POST https://<your-foundry-resource>.services.ai.azure.com/anthropic/v1/messages`, bearer token from `AzureCliCredential`.

Deployment `fsiws-claude-haiku-5-5`:

| Token scope | `anthropic-version` | Extra parameter | HTTP | Detail |
|---|---|---|---|---|
| `https://ai.azure.com/.default` | `2023-06-01` | none | 200 | `end_turn` |
| `https://ai.azure.com/.default` | `2023-06-01` | `temperature=0.0` | 400 | `` `temperature` is deprecated for this model. `` |
| `https://ai.azure.com/.default` | `2026-10-21` | none | 200 | `end_turn` |
| `https://ai.azure.com/.default` | `2026-10-21` | `temperature=0.0` | 400 | `temperature: Extra inputs are not permitted` |
| `https://cognitiveservices.azure.com/.default` | `2023-06-01` | none | 200 | `end_turn` |
| `https://cognitiveservices.azure.com/.default` | `2023-06-01` | `temperature=0.0` | 400 | `` `temperature` is deprecated for this model. `` |
| `https://cognitiveservices.azure.com/.default` | `2026-10-21` | none | 200 | `end_turn` |
| `https://cognitiveservices.azure.com/.default` | `2026-10-21` | `temperature=0.0` | 400 | `temperature: Extra inputs are not permitted` |

Deployment `claude-sonnet-5-5` (no-temperature rows only, to keep traffic small): all four scope × version combinations returned 200 `end_turn`.

## Probe 2: SDK default header (`anthropic` 2.18.0, `AnthropicFoundry(resource="<your-foundry-resource>", azure_ad_token_provider=…)`, scope `https://ai.azure.com/.default`)

| SDK | `anthropic-version` sent | HTTP | stop | Usage |
|---|---|---|---|---|
| anthropic 2.18.0, default | `2026-10-21` | 200 | `end_turn` | in 14, out 4 |
| anthropic 2.18.0, `default_headers={"anthropic-version": "2023-06-01"}` | `2023-06-01` | 200 | `end_turn` | in 14, out 4 |

## Live smoke and tenant pin

`FSI_WORKSHOP_LIVE=1 pytest tests/smoke -m live` with the local `config/models.yaml`: the first run failed 4 of 5 with `400 Token tenant 72f988bf-… does not match resource tenant`, because `AzureCliCredential()` used the CLI's default tenant. After `get_credential()` started passing `AZURE_TENANT_ID` to the CLI credential, the run passed **5 of 5** (sonnet and small roles; `anthropic-version: 2026-10-21`; the small role answered as `claude-haiku-5-5`).

## Native Agent SDK mode and the tenant (added 2026-12-15, review round 1)

One native request (`claude-agent-sdk` 0.2.190, bundled Claude Code runtime, `CLAUDE_CODE_USE_FOUNDRY=1`, `ANTHROPIC_FOUNDRY_RESOURCE`, `setting_sources=[]`) from a machine whose Azure CLI default tenant is not the resource tenant returned `400 Token tenant <other-tenant> does not match resource tenant`. The runtime builds `getBearerTokenProvider(new DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default")` with no tenant option, so its CLI credential ignores `AZURE_TENANT_ID`. It also reads `ANTHROPIC_FOUNDRY_AUTH_TOKEN` before that credential.

What T6 does about it: `agent_sdk_env()` removes `ANTHROPIC_FOUNDRY_AUTH_TOKEN` and the unused locator, reads the CLI profile's default tenant, and stops with the remedy when it differs from `AZURE_TENANT_ID` (verified live on the same machine: the guard raised before any request). `WORKSHOP_AGENT_SDK_AZURE_CONFIG_DIR` gives the Agent SDK its own CLI profile signed in with `az login --tenant`. Signing that profile in by device code is blocked in the reference tenant by Conditional Access (managed device required), so the positive native run through a dedicated profile needs an interactive sign-in. Until that run is recorded here, that route is covered by unit tests only.

A second trap from the same run: with user settings loaded, an `env` block in `~/.claude/settings.json` is applied on top of the process environment. In this case it re-introduced a base URL and produced `baseURL and resource are mutually exclusive`. The lab helpers pass `setting_sources=[]` or `["project"]`.

## Conclusions

1. **Scope.** Both audiences are accepted for inference on this resource. The workshop standardises on **`https://ai.azure.com/.default`** (the Foundry audience, plan §4.5), and keeps `https://cognitiveservices.azure.com/.default` as a documented fallback constant.
2. **API version.** Foundry accepts **`2026-10-21`** (the anthropic 2.x default) for Claude 5.5 Hosted on Azure. The `default_headers` fallback to `2023-06-01` also works and stays available as a config switch (`foundry.anthropic_version`), off by default.
3. **Sampling.** `temperature` returns 400 on Claude 5.5 under **both** API versions: "deprecated for this model" under `2023-06-01`, a schema error under `2026-10-21`. The fallback header does not bring sampling parameters back.
4. **Haiku.** Haiku 5.5 is now deployed (`fsiws-claude-haiku-5-5`), so the `small` role no longer needs a Sonnet substitute.
5. **Environment trap seen during the probe.** A shell that already exports `ANTHROPIC_FOUNDRY_BASE_URL` makes `AnthropicFoundry(resource=...)` raise `base_url and resource are mutually exclusive`, because the SDK reads that variable whenever no explicit `base_url` argument is passed. After review finding F86, `clients.py` always passes an explicit `base_url` (derived from `foundry.resource` when only the resource is configured), which wins over both locator variables; `tests/unit/test_claude_stack.py::test_resource_config_ignores_ambient_locators` covers it with the real SDK constructor. An exported `ANTHROPIC_FOUNDRY_API_KEY` would win over the token provider; `assert_no_key_credentials()` refuses it.

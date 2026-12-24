# 00-setup - Workshop readiness

| Field | Value |
| --- | --- |
| Tier | Core |
| Duration | 30 minutes |
| Live priority | Required |
| Capability status | `stable` - workshop code, no preview dependencies |
| Last verified | 2026-08-31 against the reference Foundry resource (East US 2, Hosted on Azure) |
| Deliverable | A passing preflight report that contains no secrets |
| Concepts | [Workshop overview](../docs/README.md) |

## 1. Learning objectives

By the end of this lab you can:

1. Authenticate to Microsoft Foundry with Microsoft Entra ID and no API key.
2. Explain why this workshop has no key-based fallback, and what that costs you.
3. Run `fsi-workshop preflight` and read every line of its report.
4. Identify the two capacity numbers that decide whether a live class will work.
5. Recognise a leaked-credential failure before it reaches a commit.

## 2. Example scenario and business role

You are a **platform engineer at Meridian Financial Group**, a mid-size bank and
insurer. Meridian's architecture review board has approved a time-boxed PoC using
Claude models on Microsoft Foundry. Before any of the analytics or operations
teams write a line of prompt code, you have to prove the environment is sound:
the right identity, the right models, enough capacity, and no long-lived secrets
anywhere.

Use this check before choosing live work from the 62 notebooks. If access isn't
ready, try the [payment release challenge](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/)
without an account and record the setup gap as an owned follow-up.

## 3. Architecture

```mermaid
flowchart LR
    A["Learner workstation<br/>fsi-workshop CLI"] -->|"1 - az login<br/>device code or browser"| B["Microsoft Entra ID"]
    B -->|"2 - bearer token<br/>scope ai.azure.com"| A
    A -->|"3 - POST /anthropic/v1/messages<br/>Authorization: Bearer"| C["Microsoft Foundry<br/><your-resource>.services.ai.azure.com"]
    C -->|"4 - RBAC check<br/>Cognitive Services User"| D["Deployment<br/>claude-sonnet-5-5"]
    D -->|"5 - response + usage"| A
    C -.->|"local auth disabled<br/>API keys rejected"| E["(no key path)"]
```

**Alt text:** A five-step flow from the learner workstation to Microsoft Foundry.
The workstation signs in to Microsoft Entra ID, receives a bearer token, calls the
Foundry Anthropic endpoint with that token, Foundry performs an RBAC check, and
the Claude Sonnet deployment returns a response. A dashed branch shows that the
API-key path is disabled.

**Text-equivalent description.** There is exactly one authentication path in this
workshop. The learner runs `az login`, which establishes a Microsoft Entra ID
session on the workstation. The `fsi-workshop` CLI then asks that session for a
bearer token scoped to `https://ai.azure.com/.default`. Every call
to the Foundry Anthropic-compatible endpoint carries that token in an
`Authorization: Bearer` header. Foundry validates the token, checks that the
signed-in identity holds a role that permits inference on the account, and routes
the request to the named deployment. The second, dashed branch in the diagram is
the API-key path that most Anthropic tutorials use. It is greyed out because the
Foundry account has `disableLocalAuth` set to true - keys are refused by the
platform, not merely discouraged by this repository.

## 4. Prerequisites and cost ceiling

| Requirement | How to check |
| --- | --- |
| Python 3.13 recommended; 3.11–3.14 supported | `uv python find 3.13` |
| uv 0.13.13 | `uv --version`; [installation guide](https://docs.astral.sh/uv/getting-started/installation/) |
| Azure CLI 2.60 or later | `az version` |
| Azure Developer CLI and Foundry extension, for hosted labs | `azd version`; `azd ext list` |
| An enabled, eligible subscription | Confirm tenant and subscription in `.env`; review the category check with your facilitator |
| Inference access on the Microsoft Foundry account | Preflight checks assignments for your signed-in identity. A manual result requires an effective-access check. |
| Deployments for `opus`, `sonnet` and `small` | Compare the three configured roles with the live inventory |

**Budget the smoke test before enabling it.** Full preflight requests a short
reply capped at 16 output tokens on the configured Sonnet 5.5 role. Use the
rates in `config/models.yaml` and allow for [SDK retries](../src/fsi_workshop/clients.py).
An HTTP 400 with no version pinned can trigger a separate API-version probe.
If retries aren't authorized, use `--offline` to skip inference entirely.
A successful smoke receipt records the deployment and token counts, not a billing total.

Use `fsi-workshop preflight --offline` while diagnosing setup. This skips
inference but still reads Azure. Only `validate-config` is fully local.
If a prerequisite fails, preflight skips the paid call.

### 4.1 Subscription eligibility - check this at T-14, not on the day

"An Azure subscription" is not sufficient. Claude on Microsoft Foundry has
subscription-type exclusions, and they are not obvious from the portal until a
deployment fails.

| Subscription type | Can deploy Claude |
| --- | --- |
| Paid (Pay-as-you-go, MCA, EA) | Yes |
| Free trial | No |
| Student | No |
| Credit-based | No |
| Enterprise accounts in South Korea | No |
| CSP | No |

There is a second, separate restriction that catches the same people. A
Marketplace-wide prerequisite blocks Student, Visual Studio Enterprise and Free
credit subscriptions from purchasing SaaS offers at all. That is where the
"my MSDN subscription will not work" problem actually lives, and it is a
different rule from the Claude-specific list above. Cite both when a learner
asks, because fixing one does not fix the other.

Pay-as-you-go is eligible but its **default quota is frequently too small for a
synchronised cohort**. Eligibility and capacity are different questions, and
passing the first tells you nothing about the second. See the capacity
arithmetic in the facilitator guide.

REJECTED: telling learners to bring their own subscription, because the
combination of these exclusions and default quota means a predictable minority
of a class cannot participate, and you discover which minority at T-0. The
workshop assumes an instructor-provisioned tenant.

### 4.2 The first deployment signs a commercial agreement

This is a procurement fact, not a setup detail, and it is the strongest single
argument for an instructor-provisioned lab tenant.

In the portal, the first Claude deployment in a subscription requires reviewing
Azure Marketplace terms, selecting an industry, and choosing **Agree and
Proceed**. That click accepts Anthropic's commercial terms on behalf of the
organisation.

In infrastructure-as-code it is worse, because there is no click. Both the Bicep
and Terraform variants of the official Azure starter kit send a
`modelProviderData` block containing `organizationName`, `countryCode` and
`industry`, and the Cognitive Services resource provider uses it to auto-sign
the Marketplace offer for Anthropic Claude with no manual click-through.

Two consequences a facilitator must be able to state plainly:

- **Running `azd up` accepts a vendor commercial agreement on your
  organisation's behalf.** A learner running that command in a corporate
  subscription has done something their procurement function may reasonably
  expect to have been asked about.
- **The attestation fields must be truthful.** `organizationName`, `countryCode`
  and `industry` are an attestation, not form-filling.

Provisioning requirement: `industry` must be **lowercase** or deployment fails with
`AnthropicOrganizationCreationException`. Auto-signing is also conditional on
subscription entitlement; where it does not apply, pre-accept the offer with
`az term accept` before the event rather than during it.

## 5. Data classification

**No customer data is needed.** The live smoke prompt is `Reply with exactly: READY`.
Preflight also reads Azure configuration. Reports can include identity, resource,
subscription and deployment names. Keep them private and redact before sharing.

All datasets used in later labs are synthetic, generated deterministically by
`src/fsi_workshop/generate_data.py`. See `data/synthetic/README.md`.

## 6. Environment variables and authentication path

Copy `.env.example` to `.env` and fill in the four values that identify your
environment:

```text
AZURE_SUBSCRIPTION_ID=<your subscription guid>
AZURE_TENANT_ID=<your tenant guid>
AZURE_RESOURCE_GROUP=<the resource group holding the Foundry account>
WORKSHOP_ENV_NAME=<a label for your environment, used in report headers>
```

Then copy `config/models.example.yaml` to `config/models.yaml` and set your
deployment names.

Leave `ANTHROPIC_FOUNDRY_API_KEY` and `ANTHROPIC_FOUNDRY_AUTH_TOKEN` unset.
[Preflight](../src/fsi_workshop/cli.py) rejects either because they override the
Entra sign-in. Do not add a generic API key for the Agent SDK either.

In `.env`, set exactly one of `ANTHROPIC_FOUNDRY_RESOURCE` and
`ANTHROPIC_FOUNDRY_BASE_URL`. In `config/models.yaml`, use the matching
`foundry.resource` or `foundry.base_url` for the same account.

## 7. Step-by-step exercise

### Step 1 - Create the environment

```powershell
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
source .venv/bin/activate
```

The sync command creates `.venv` and installs the exact versions in `uv.lock`.
Select that environment as both the VS Code interpreter and notebook kernel.
The `dev` dependency group is included by default; `--all-extras` adds every
workshop SDK supported by your Python version:

| Group or extra | Gives you | Used for |
| --- | --- | --- |
| `dev` group | pytest, ruff, mypy and audit tooling | Offline quality gates |
| `notebooks` | ipykernel, nbclient and nbformat | VS Code notebook kernel and automated execution |
| `agent-sdk` | `claude-agent-sdk` | Agent SDK notebooks and the hosted-agent comparison |
| `foundry` | `azure-ai-projects` and requests | Foundry Agent Service and provisioning scripts |
| `search`, `content` | Search and Content Understanding SDKs | Knowledge and document labs |
| `telemetry`, `eval` | Tracing and evaluation SDKs | Observability and evaluation labs |
| `agent-framework`, `hosting` | Exactly pinned framework sub-packages and hosting SDKs | Framework and hosted-agent labs |
| `redteam` | Evaluation red teaming dependencies | Red teaming on Python 3.11–3.13; omitted on 3.14 |

The Agent Framework meta-package is excluded; the lock selects the individual
packages the labs need. Governance tooling has a
[separate environment](../governance/README.md) because its OpenAI dependency
conflicts with the Foundry SDK. Do not install it into the workshop `.venv`.

Expect `agent-sdk` to be slow: it downloads about **240 MB**, almost all of it a
bundled Claude Code binary (`claude_agent_sdk/_bundled/claude.exe` on Windows,
239 MB). That is also why you do not need Node installed for that track. Run
this install before the workshop starts, not during it.

For a corporate package mirror or a machine without uv, use the
[hashed pip fallback](../requirements/README.md). It installs the same exported
lock rather than resolving fresh dependency versions. The notebook tooling is
kept separate from the core CLI; VS Code provides the notebook interface, so
the heavy Jupyter meta-package is unnecessary.

For hosted labs, install the Foundry extension once:

```text
azd ext install microsoft.foundry
```

### Step 2 - Sign in

```powershell
az login --tenant <your tenant guid>
```

Preflight checks the subscription named by `AZURE_SUBSCRIPTION_ID` in `.env`
directly (`az account show --subscription <id>`). It never reads or changes
the Azure CLI's machine-wide default subscription, so you don't need
`az account set`, and other tools on a shared machine keep their default.

### Step 3 - Configure

```powershell
Copy-Item .env.example .env
Copy-Item config\models.example.yaml config\models.yaml
```

Edit both. `config/models.yaml` is gitignored because it contains your
deployment names and your negotiated capacity numbers, which are environment
detail rather than shareable content.

### Step 4 - Validate the configuration offline

```powershell
fsi-workshop validate-config
```

This makes no network calls. It checks that your YAML parses, that every role
maps to a deployment, and that you have not set a locator twice.

### Step 5 - Run preflight

```powershell
fsi-workshop preflight --class-size 12
```

Use the real class size and only make the smoke call when authorized. An
`--offline` result does not prove that inference works.

### Step 6 - Read every line

Do not skim. Preflight is the only place in the workshop where the whole
environment is described in one screen. In particular, find:

- **Hosting:** Compare deployment versions with the configuration. If Lab 01 cannot corroborate hosting from quota, leave it unverified and ask the platform owner.
- **Capacity:** The two estimates cover Sonnet and Opus for the assumed load, not concurrent traffic on Haiku. A burst can still return HTTP 429. Stop, preserve the receipt and stagger the room. Do not automatically repeat a paid action.
- **Manual or warning:** Review each item with its owner. A role lookup restricted by directory permissions is neither proof of access nor proof that access is missing.

## 8. Why this works

Microsoft Entra ID issues a short-lived bearer token for a specific audience.
`azure-identity` obtains that token from the credential chain, and the Anthropic
SDK's `azure_ad_token_provider` parameter accepts a zero-argument callable that
returns a fresh token string. The SDK calls that callable on every request, so
expiry is handled without any refresh logic in the workshop code.

Two design decisions are worth stating explicitly.

**REJECTED: an API-key fallback for learners who cannot get RBAC in time,
because** the reference Foundry account sets `disableLocalAuth: true`, so a key
path would be dead code that teaches a pattern the platform refuses. Worse, it
would give learners a habit that fails their own security review later. The cost
of this decision is that a learner waiting for access must pause live calls.
Use the no-account challenge while the platform owner checks the grant.

**REJECTED: `DefaultAzureCredential` as the first credential, because** in a
classroom it silently picks up a stale managed identity or a leftover
environment-variable service principal and produces a 401 that looks like a
Foundry problem. With `AZURE_SUBSCRIPTION_ID` set, the [Python provider](../src/fsi_workshop/auth.py)
checks the selected subscription and tenant, then uses `AzureCliCredential`
for that subscription only. It never falls back to a different identity on failure.
The hosted containers have their own managed-identity path. The native Agent SDK
uses a separate [CLI profile option](../docs/09-agent-sdk.md).

## 9. Failure injection

Deliberately break the environment three ways and observe what preflight says.
Each of these mirrors a real support ticket.

### 9.1 Recognise a conflicting authentication setting

In a clean training shell, set `ANTHROPIC_FOUNDRY_API_KEY` to an obvious
non-secret placeholder. Never supply a real key. Run `fsi-workshop validate-config`.
The `Entra-only credentials` check should show `[fail]` and name the variable,
not show its value. Close that shell before continuing.

### 9.2 Point at a deployment that does not exist

In `config/models.yaml`, change the `sonnet` role's `deployment` to
`claude-sonnet-9`. Run `fsi-workshop preflight --offline`.

Expected: `Role 'sonnet' -> claude-sonnet-9` moves to `[fail]` with a remediation
naming the deployments that do exist. Revert the change.

### 9.3 Set both locators

In a clean training shell, set both `ANTHROPIC_FOUNDRY_RESOURCE` and
`ANTHROPIC_FOUNDRY_BASE_URL` to non-empty sample values. Run
`fsi-workshop validate-config`. The `Foundry locator` check should fail
without contacting Azure. Close that shell before continuing.

## 10. Security and responsible-AI checkpoint

- [ ] `.env` is listed in `.gitignore` and is not staged.
- [ ] `config/models.yaml` is gitignored.
- [ ] No token, key or connection string appears in your terminal scrollback.
      Preflight reports token presence only. Remove identifying details from any
      example you share; do not post the original report.
- [ ] For an authorized live check, you can identify the caller and verify
      its effective access with the account owner.
- [ ] You can distinguish a skipped smoke check from billable inference
      attempts, including retries.

## 11. Knowledge check

1. Preflight passes every check but the smoke call returns 401. Name two causes
   that preflight cannot detect and explain how you would distinguish them.
2. Your class has 20 learners. Sonnet is 20 RPM and 20,000 ITPM. Assuming an
   average of 2,500 uncached input tokens per request and 80 percent of learners
   running the same cell at once, does the class fit? Which limit binds? What
   separate limit must you check for long outputs?
3. Why does the repository refuse to ship a key-based fallback even though a key
   would be simpler for a two-hour workshop?
4. What is the difference between `foundry.resource` and `foundry.base_url`, and
   why can you not set both?

## 12. Stretch challenge

Add a preflight check of your own. A good candidate: verify that the Application
Insights connection string in `.env`, if present, belongs to a resource in the
same subscription. Follow the existing pattern in `src/fsi_workshop/cli.py` -
add a `Check` with a status, a detail and a remediation, and make sure the
detail never contains a secret.

## 13. Expected output

An abbreviated, schematic example, not a live-run receipt. Placeholders stand
for the installed versions, operator-verified deployments and measured usage;
your names, roles and capacity values will differ.

```text
+--------+----------------------------------+------------------------------------------+
|        | Check                            | Detail                                   |
+--------+----------------------------------+------------------------------------------+
| [ ok ] | Python version                   | <installed supported version>             |
| [ ok ] | anthropic SDK                    | <locked 2.x version>                     |
| [ ok ] | Entra-only credentials           | no Foundry key/token variables set       |
| [ ok ] | Foundry locator                  | base_url set                             |
| [ ok ] | Secret hygiene: .gitignore       | .env is ignored                          |
| [ ok ] | Azure CLI sign-in                | you@example.com | your-subscription     |
| [ ok ] | Foundry resource                 | <your-resource> (eastus2) kind=AIServices     |
| [ ok ] | API key authentication           | disabled at the resource (Entra enforced)|
| [ ok ] | Role 'sonnet'                    | claude-sonnet-5-5 v2; <observed limits>   |
| [ ok ] | Role 'small'                     | claude-haiku-5-5 v2; <observed limits>    |
| [ ok ] | Role 'sonnet' hosting            | azure (model.version 2)                  |
| [ ok ] | Entra token                      | <obtained, redacted>                     |
| [ ok ] | Inference smoke call             | <deployment> -> 'READY'; <usage>          |
+--------+----------------------------------+------------------------------------------+
```

Status is shown as a word in brackets as well as a colour, so the report is
readable in a monochrome terminal and by a screen reader.

## 14. Automated validation

```powershell
fsi-workshop preflight --class-size 12 --offline --json-out .artifacts/preflight.json
pytest tests/unit -q
```

Preflight exits non-zero if any check fails. The JSON output is the artifact to
attach to a support request; it is already redacted.

## 15. Cleanup

Nothing to clean up. This lab creates no cloud resources. If you want to reset
your local state, delete `.venv`, `.env`, `config/models.yaml` and `.artifacts/`.

### 15.1 Facilitator teardown - the 48-hour quota hold

This subsection is for whoever provisioned the environment, not for learners.
It is the most common cause of the *second* workshop in a series failing.

Deleting a Foundry account does not immediately release its quota. A deleted
account sits in soft-delete and **continues to count against your per-model TPM
quota for up to 48 hours**. Run two events on the same subscription in the same
week and the second one fails a capacity check for reasons that look nothing
like the cause, because the pool is being held by an account that no longer
appears in the portal.

Tear down with the purge flag, always:

```powershell
azd down --force --purge
```

If the account was created by hand rather than by `azd`, reclaim it manually:

```powershell
az cognitiveservices account list-deleted
az cognitiveservices account purge --name <account> --resource-group <rg> --location <region>
```

`az cognitiveservices account list-deleted` is also the diagnostic. If preflight
reports less quota than you believe you have, run it before you raise a support
request - the answer is usually sitting in that list.

## 16. Primary sources

| Topic | URL |
| --- | --- |
| Azure Identity for Python | https://learn.microsoft.com/python/api/overview/azure/identity-readme |
| Microsoft Foundry documentation | https://learn.microsoft.com/azure/ai-foundry/ |
| Intro to Claude | https://platform.claude.com/docs/en/intro |
| Claude pricing | https://platform.claude.com/docs/en/about-claude/pricing |
| Claude subscription eligibility and hosting comparison | https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/claude-models-hosting-comparison |
| Models from partners, including Marketplace prerequisites | https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-from-partners |
| Claude in Microsoft Foundry, including Marketplace terms | https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry |
| Official Claude on Azure starter kit (`modelProviderData`, `--purge`) | https://github.com/Azure-Samples/claude |

Sections 4.1, 4.2 and 15.1 are derived from those last four sources and were
last verified on 2026-08-30. They describe platform and procurement behaviour
that changes without notice - re-verify before delivering. The full
capability-by-capability record, including what has and has not been tested
against a live endpoint, is in
[the compatibility matrix](../docs/compatibility.md).

## 17. Accessibility notes

- Every status is a word (`[ ok ]`, `[fail]`, `[warn]`, `[man ]`, `[skip]`) as
  well as a colour. Nothing in this lab depends on distinguishing red from green.
- The entire lab is keyboard-only. No step requires a mouse or the Azure portal.
- If your terminal wraps the table badly, use `--json` and read the file instead.
- The Mermaid diagram above has both alt text and a prose text-equivalent in
  section 3, so it can be skipped without losing information.

## 18. Minimum live path and safe stop point

This lab is **required**. Nothing later works without it.

**Safe stop point:** after Step 5 produces a report. If preflight fails only on a
capacity check, you may still proceed through notebooks 01-05 as an individual - capacity
failures are about synchronised classes, not about whether a single call works.
If preflight fails on identity, resource or deployment checks, stop and fix them.

## 19. Negative tests

These are the exact platform responses this environment returns. They are
recorded here because a learner who sees them later should recognise them as
expected behaviour rather than a broken lab.

| Trigger | Expected result |
| --- | --- |
| `ANTHROPIC_API_KEY` set in the environment | preflight `Entra-only credentials` fails |
| Both `resource` and `base_url` configured | `ValueError: base_url and resource are mutually exclusive` |
| Neither `api_key` nor `azure_ad_token_provider` passed | `AnthropicError` raised by the SDK constructor |
| API key sent to an account with `disableLocalAuth: true` | 401 from the platform, regardless of key validity |

## 20. Lab scope boundaries

Preflight proves your environment can reach a Claude deployment as you. It does
not prove much beyond that, and the difference matters when someone asks whether
the workshop is "ready".

It does not provision anything. It reads state and reports; it will not create a
resource group, deploy a model, raise a quota or grant you a role. Every failure
it reports is one a human has to go and fix.

It does not check the other identities involved. Notebooks 34-36 register agents in
Foundry, and notebook 36's hosted agents authenticate with their **own** managed
identities, which need their own role assignments. Preflight knows nothing about
those - it checks the identity running the notebook.

It does not validate the room. A green preflight on the facilitator's laptop says
nothing about twelve learners on a conference network behind a proxy, and the
capacity check models simultaneous load arithmetically rather than by generating
it. Nor does it check network egress, corporate TLS interception, or whether the
Jupyter kernel your IDE picked is the virtual environment you installed into -
the most common cause of "preflight passed but the notebook cannot import
anything".

Finally, it does not tell you anything about cost. See
[docs/delivery/cost-model.md](../docs/delivery/cost-model.md).

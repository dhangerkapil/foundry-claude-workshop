# Cleaning up Foundry artefacts after a delivery

The workshop notebooks and provisioning scripts never delete anything.
Notebooks 34-35 create prompt agents; facilitator scripts provision the Toolbox,
attempt the Foundry Skill, and deploy
the hosted agents used by notebook 36. Those artefacts remain in the real Foundry
project for inspection.

This page is the deliberate, human counterpart to that policy: what accumulates,
why we chose accumulation over teardown, and the exact commands to reclaim the
project when you actually want to.

## Why nothing self-deletes

The Azure SDK samples this workshop is built from all end the same way:

```python
finally:
    project_client.agents.delete_version(agent_name=agent_name, agent_version=v, force=True)
```

That is right for a sample and wrong for a workshop.

- **Delegates inspect the portal after the lab, not during it.** The portal is a
  separate browser tab. Someone runs notebook 34, goes to lunch, opens Foundry, sees an
  empty agent list, and concludes the lab did not work. They will not connect the
  empty list to a `finally:` block that ran twenty minutes earlier.
- **The project is shared.** Other people's agents live in it. A teardown loop that
  matches on a name prefix is one typo away from deleting something that was not ours.
- **The artefacts are the evidence.** "Claude runs on the Agents API" is a claim.
  A running `fsiws-nb34-fraud-analyst` you can open, inspect and re-run is proof.

REJECTED: teardown at the end of each notebook, because the artefact is the
deliverable. The cost is that the project fills up. That cost is real and this page
is how you pay it.

REJECTED: a `--cleanup` flag on `scripts/provision_foundry_agents.py`, because a
flag that deletes from a shared project will eventually be run by someone who
thought it only touched their own agents. Deletion stays manual and explicit.

## What a delivery leaves behind

See the [16 December inventory](#inventory-on-16-december-2026) for the resources actually observed and their retention costs.

After provisioning and one full run of notebooks 34-36 against a project - that is
`34-claude-agents-in-foundry.ipynb`, `35-toolbox-and-skills.ipynb` and
`36-hosted-claude-agent.ipynb`:

| Artefact | Names | Notes |
|---|---|---|
| Prompt agents | `fsiws-analyst-tools`, `fsiws-quant-code`, `fsiws-fraud-triage`, `fsiws-credit-memo-opus` | created by `scripts/provision_foundry_agents.py` |
| Prompt agents | `fsiws-nb34-fraud-analyst`, `fsiws-nb34-tools`, `fsiws-nb34-quant`, `fsiws-nb34-research` | created by notebook 34 as delegates run cells - four per clean run, more if the probe cells are re-run |
| Prompt agent | `fsiws-nb35-grounded-fraud` | Notebook 35 creates or reuses this agent in section 3. The prerequisite checks do not create it. |
| Hosted agent | `fsiws-hosted-analyst` | deployed by the facilitator for notebook 36 (Messages API container); CPU and memory are billed while a session is active |
| Hosted agent | `fsiws-hosted-agent-sdk` | deployed by the facilitator for notebook 36 (Claude Agent SDK container); same active-session meter |
| Toolbox | `fsiws-nb35-fraud-toolbox` | Notebook 35 uses a dedicated Azure AI Search toolbox. See the [removal order](#notebook-35-search-and-mcp). |
| Skill | `fsiws-fraud-triage-procedure` | Linked storage blocked the package upload (HTTP 403). GET returned HTTP 409 `Creating` with no versions. Keep the registration and see the [skills prerequisite](skills-prerequisites.md). |
| Assistants | `fsiws-assistants-probe-<deployment>` | created by the legacy-API incompatibility demo in notebook 34, one per deployment probed |
| Model deployment | `fsiws-claude-haiku-5-5` | `claude-haiku-5-5` version 2 (Hosted on Azure), GlobalStandard, capacity 50, tag `purpose=fsi-workshop`; created additively on the reference Foundry account on 2026-12-14 for the `small` role (AgentBus T6). Pay-per-token; holds 50 units of Haiku 5.5 quota while it exists |
| Search service | `fsiws-iq-261214` | T16, created 2026-12-15 in West US, Basic, one replica and partition, Entra-only; **continues hourly billing while provisioned**. Facilitator owns explicit manual removal after retaining evidence. Exact resource ID is in ignored provisioning receipts |
| Search index / knowledge source / knowledge base | `fsiws-policy-v1` / `fsiws-policy-source-v1` / `fsiws-policy-kb-v1` | Notebooks 41-42 create dedicated objects when absent; synthetic current D05 policies only, minimal extractive mode. Inspect before manually removing these exact objects; never prefix-match shared resources |
| Content Understanding account | `fsiws-cu-261214` | T16, West US, AIServices S0, Entra-only. Facilitator retains analyzer and usage evidence before manual removal of this exact account |
| CU model deployments | `fsiws-cu-gpt55`, `fsiws-cu-embedding` | On 2026-12-17 the new GPT 5.5 deployment reached capacity 10. The existing embedding deployment remained at version 1, capacity 1. The retired support deployment returned GET 404 on 2026-12-16 at 11:01:37 UTC. See [notebook 43 cleanup](#notebook-43-content-understanding). |
| CU analyzer | `fsiws_loan_v2` | The 2026-12-17 setup check created, verified and removed this analyzer. Check again after delivery. The historical loan analyzer observed on 2026-12-16 was left alone. |
| Resource-scope RBAC | Search Service Contributor, Search Index Data Contributor; Cognitive Services User | Three deterministic assignments to the signed-in facilitator, scoped only to the new Search/CU resources. Exact IDs in `.artifacts/knowledge-iq/*role.json`; manually revoke only those IDs if retaining the accounts |
| Web IQ billing resource | `fsiws-web-iq-261214` | T16, Global, WebIQ.Grounding G3, statistics disabled. Resource creation does not establish runtime entitlement or profile binding. Retain exact private receipt, then facilitator removes only this account when no longer needed |
| Web IQ application and service principal | `fsiws-web-iq-t16` | Created additively for the app-only profile feasibility probe; exact new IDs in `.artifacts/t16/webiq-identity-receipt.json`. No customer permissions are implied by their existence. Facilitator owns manual removal of only these new objects and any recorded credentials/bindings |
| Temporary Web IQ Entra application credential | One-hour credential on the dedicated Web IQ app; exact key ID in private probe receipts | **Checked 2026-12-16 11:08:42 UTC:** expired since 2026-12-15T06:08:11Z; credential metadata remains present. No secret was retrieved and no revocation is claimed. Expiry does not remove the app, service principal or Web IQ billing resource |

The Knowledge/IQ inventory uses dated receipts from T16 and T108. Tenant, subscription,
principal, billing and application IDs stay out of this public inventory.
The attempted disabled Entra test-user creation returned 403 and created no user.

**Older runs used different names.** Agents created before the notebooks were renumbered
carry the `fsi-lab22-*` and `fsi-lab23-*` prefixes - `fsi-lab22-fraud-analyst`,
`fsi-lab23-grounded-fraud` and their siblings. Those are the same agents under their previous
names, and they are **still sitting in the project**, because nothing in this workshop deletes
anything and that is deliberate. Expect to see both generations in the inventory of any project
that has hosted more than one delivery, and do not assume an `fsi-lab*` agent belongs to someone
else - check it against this table before you leave it alone.

**Treat that table as illustrative, not authoritative.** It is hand-maintained, so
it drifts the moment anyone adds a lab or runs a probe. When we last inventoried
our own project, nine agents (`probe-mcp-*`, `probe-newapi-*`, `probe-tool-*`)
were sitting there that this table never mentioned - created while developing the
compatibility matrix, invisible to every name list we had written. Discover what
is actually there before you delete anything.

Two things to know before you count them:

- **Agent versions accumulate, agents do not.** Re-running provisioning creates
  version 2, 3, 4 of the same agent. The agent list stays short while the version
  count grows. `list_versions` is where the sprawl actually shows up.
- **Toolbox versions behave the same way**, and creating one does not promote it.
  See `create_toolbox(..., make_default=True)` in `src/fsi_workshop/foundry_agents.py`.

## Notebook 35 Search and MCP

The facilitator added these resources on 17 December 2026. Retain the evidence
and check for consumers before removing anything. In a shared project, use
the exact names and assignment IDs from the private setup receipts under
`.artifacts/t106/`. Remove the resources in this order.

1. Retire any lab versions of `fsiws-nb35-grounded-fraud` created during delivery.
   Unset `FSI_TOOLBOX_MCP_CONNECTION` for the lab.
2. Remove the project connection `fsiws-nb35-fraud-user-mcp` (`RemoteTool`,
   `UserEntraToken`). Check the retained connection below before retiring its target.
3. Remove `fsiws-nb35-fraud-toolbox` including its default version 1. Remove the
   dedicated `CognitiveSearch` project connection `fsiws-nb35-fraud-search` (`AAD`).
4. At the scope of index `fsiws-nb35-fraud-patterns` only, revoke the new
   `Search Index Data Reader` and `Reader` assignments for the Foundry project
   and account managed identities. Match the four IDs in `reader-*.json`,
   `project-schema-*.json` and `account-read-*.json` before revoking them.
5. Delete only `fsiws-nb35-fraud-patterns` and its four synthetic definitions.
   Keep the existing `fsiws-iq-261214` service, its policy index, the original
   `fsiws-claude-toolbox` version 1 and default, and `fsiws-t9-toolbox-mcp`.
   The existing Search service continues to incur its hourly charge.

### Retained connection awaiting cleanup

The unused `fsiws-nb35-fraud-mcp` connection (`RemoteTool`,
`AgenticIdentityToken`) remains in the project. It is keyless and has no
idle charge. It was created during setup and has no notebook consumer.
Attempts J757 and J760 to remove it through ARM versions `2026-11-01` and
`2025-06-01` returned HTTP 502, `KeyVaultErrorException` with `Forbidden`
for the Foundry service identity. A subsequent GET returned HTTP 200.
No vault permissions were changed.

Once the vault owner resolves access, verify the exact connection and target
in the workshop project. From the repository root, the facilitator can retry
this one removal with the workshop environment loaded. Confirm a subsequent
GET returns HTTP 404.

```powershell
$binding = python -c "import sys; sys.path.insert(0, 'scripts/probes'); from _common import project_arm_id; from fsi_workshop.foundry_agents import toolbox_mcp_url; print(project_arm_id()); print(toolbox_mcp_url('fsiws-nb35-fraud-toolbox'))"
if ($LASTEXITCODE -ne 0 -or $binding.Count -ne 2) { throw "Check the workshop project settings" }
$projectId, $target = $binding
$uri = "https://management.azure.com$projectId/connections/fsiws-nb35-fraud-mcp?api-version=2026-11-01"
$props = az rest --method get --url $uri --query properties | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $props.authType -ne "AgenticIdentityToken" -or
    $props.target -cne $target -or $props.metadata.purpose -ne "fsi-workshop") {
    throw "Stop. The connection does not match the retained workshop resource."
}
az rest --method delete --url $uri
az rest --method get --url $uri
```

## Notebook 43 Content Understanding

On 17 December 2026 the facilitator added `fsiws-cu-gpt55` to
`fsiws-cu-261214` in West US. Azure returned `Succeeded` for `gpt-5.5` version
`2026-04-24`, GlobalStandard, `NoAutoUpgrade`, tag `purpose=fsi-workshop`.
West US had 10 of 1,000 units in use before creation. The first allocation
of 1 unit allowed 1,000 tokens per minute. The [historical packet](../probes/knowledge-iq.md)
used 3,799 input tokens. The facilitator raised capacity to the catalog default
of 10 for headroom. Azure confirmed 10 requests and 10,000 tokens per minute.
This reserves quota. Usage costs depend on the pages and tokens processed.

The GA `prebuilt-document` analyzer advertised both required models. Azure
rejected an additive defaults update with `DeploymentIdNotFound` because the
retired workshop deployment was gone. Creating `fsiws_loan_v2` also failed
with `DefaultDeploymentModelNotFound` before the notebook could supply its
per-request mappings. The facilitator removed the obsolete model key,
redirected the broken completion alias and added the missing completion
alias and model key. Both embedding entries stayed unchanged.

After the repair, the notebook's exact analyzer definition returned HTTP 201.
A GET confirmed `ready`, both model families, three extraction fields and
confidence settings. The facilitator removed only that temporary analyzer
(DELETE 204, GET 404). The next run creates it again. This check submitted
no document, ran no analysis and made no model calls. Private receipts are
under `.artifacts/t108/` in `readback-*.json`, `defaults-*.json` and `ready-*.json`.

<details>
<summary>Account defaults and rollback record for 17 December 2026</summary>

The endpoint for these JSON objects is
`https://fsiws-cu-261214.cognitiveservices.azure.com/contentunderstanding/defaults?api-version=2025-11-01`.
PATCH uses `application/merge-patch+json`.

**Retired mapping history, 2026-12-17 before repair**
`{"modelDeployments":{"gpt-4.1-mini":"fsiws-cu-gpt41mini","text-embedding-3-large":"fsiws-cu-embedding","prebuilt-analyzer-completion-mini":"fsiws-cu-gpt41mini","prebuilt-analyzer-embedding":"fsiws-cu-embedding"}}`

**Verified GET after repair, 2026-12-17**
`{"modelDeployments":{"text-embedding-3-large":"fsiws-cu-embedding","prebuilt-analyzer-completion-mini":"fsiws-cu-gpt55","prebuilt-analyzer-embedding":"fsiws-cu-embedding","gpt-5.5":"fsiws-cu-gpt55","prebuilt-analyzer-completion":"fsiws-cu-gpt55"}}`

**Historical inverse PATCH, 2026-12-17, for audit only**
`{"modelDeployments":{"gpt-4.1-mini":"fsiws-cu-gpt41mini","text-embedding-3-large":"fsiws-cu-embedding","prebuilt-analyzer-completion-mini":"fsiws-cu-gpt41mini","prebuilt-analyzer-embedding":"fsiws-cu-embedding","gpt-5.5":null,"prebuilt-analyzer-completion":null}}`

Do not replay the historical inverse. It points to a retired deployment
that Azure rejected. Keep the embedding entries and remove the three
workshop completion bindings as described below.

</details>

### Remove the notebook 43 support deployment

First retain delivery evidence and confirm no analyzer or other consumer
still needs this deployment. If a later class created `fsiws_loan_v2`,
inspect its ownership and retire it after the class. Leave other analyzers,
the account and `fsiws-cu-embedding` intact.

From PowerShell 7 with the mapped workshop environment loaded, check the
deployment and defaults before changing them. For a capacity-only rollback,
keep the bindings and PUT the original `.artifacts/t108/request-1.json` to the
deployment URL below with ARM API `2025-06-01`, then verify capacity 1.
For full removal, run the following after checking for consumers.

```powershell
$ErrorActionPreference = "Stop"
$sub = $env:AZURE_SUBSCRIPTION_ID
$group = $env:AZURE_RESOURCE_GROUP
if (-not $sub -or -not $group) { throw "Load the workshop subscription and resource group" }
$account = "fsiws-cu-261214"
$name = "fsiws-cu-gpt55"
$id = "/subscriptions/$sub/resourceGroups/$group/providers/Microsoft.CognitiveServices/accounts/$account"
$url = "https://management.azure.com$id/deployments/$($name)?api-version=2025-06-01"
$d = az rest --subscription $sub --method get --url $url | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $d.name -ne $name -or $d.tags.purpose -ne "fsi-workshop" -or
    $d.properties.model.name -ne "gpt-5.5" -or $d.properties.model.version -ne "2026-04-24") {
    throw "Check deployment ownership and version"
}
$cu = "https://$account.cognitiveservices.azure.com/contentunderstanding/defaults?api-version=2025-11-01"
$token = az account get-access-token --subscription $sub --resource https://cognitiveservices.azure.com/ --query accessToken -o tsv
if ($LASTEXITCODE -ne 0) { throw "Check workshop sign-in" }
$headers = @{Authorization="Bearer $token"}
$before = (Invoke-RestMethod -Uri $cu -Headers $headers).modelDeployments
$keys = "gpt-5.5", "prebuilt-analyzer-completion", "prebuilt-analyzer-completion-mini"
if ($before.psobject.Properties.Name.Count -ne 5 -or
    $before.'text-embedding-3-large' -ne "fsiws-cu-embedding" -or
    $before.'prebuilt-analyzer-embedding' -ne "fsiws-cu-embedding") {
    throw "Review changed bindings before cleanup"
}
$drop = @{}
foreach ($key in $keys) {
    if ($before.$key -ne $name) { throw "Review changed binding for $key" }
    $drop[$key] = $null
}
$patch = @{modelDeployments=$drop} | ConvertTo-Json
Invoke-RestMethod -Method Patch -Uri $cu -Headers $headers -ContentType "application/merge-patch+json" -Body $patch
$after = (Invoke-RestMethod -Uri $cu -Headers $headers).modelDeployments
if (-not $after -or $after.psobject.Properties.Value -contains $name) { throw "Check remaining bindings" }
foreach ($p in $before.psobject.Properties) {
    if ($p.Name -notin $keys -and $after.($p.Name) -ne $p.Value) { throw "Review preserved bindings" }
}
az rest --subscription $sub --method delete --url $url --headers "If-Match=$($d.etag)"
if ($LASTEXITCODE -ne 0) { throw "Check deployment state before proceeding" }
az rest --subscription $sub --method get --url $url
```

Confirm the last GET returns HTTP 404 after deletion completes. Stop on any
other error. The teardown commands have not been run on the retained deployment.

## Cost while artefacts and sessions exist

- **Prompt agents, toolboxes, skills: no idle cost.** They are control-plane records.
  You pay for the model tokens when someone runs them, and nothing when nobody does.
- **Hosted-agent registration is not indefinite compute billing.** The deployment
  script creates two hosted agents by default. Each invoked agent gets its own
  sandbox session, and CPU plus memory are billed while that session is active,
  including the warm window after a request. The timeout is 5 to 60 minutes,
  default 15. Foundry then deprovisions compute and documents no cost while the
  agent is not serving requests. A later invocation provisions compute again.
  The source is Microsoft Learn's
  [hosted-agent platform details](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents#platform-details).

  Active-session pricing is region- and shape-specific, so this page does not
  quote a unit rate. Check current pricing for your region and CPU/memory shape. Keep or
  remove the registered versions based on ownership, data retention, and project
  hygiene - not on a false claim that an unused endpoint bills forever.

## Taking inventory

Always look before you delete. Both of these are read-only:

```bash
python scripts/provision_foundry_agents.py --list   # agents with the fsiws- prefix
python scripts/provision_foundry_agents.py --all    # all agents, before cleanup
```

Use `--all` before cleanup. It lists every agent in the project and flags
names outside the current `fsiws-` prefix for ownership checks. Both commands
print skill and toolbox names without filtering by prefix. Check each name
against the project and the creation receipt before deciding who owns it.

An earlier inventory found 81 agents in the shared project. Twelve had the
old `fsi-` prefix and nine were our `probe-*` leftovers. **Another workshop
owned the other 60**, including `BankingAssistantAgent` and `bank-teller-workflow`.
The same inventory included our `fsi-claude-toolbox` and another team's
`atd-recovery-tools`.

## The delete calls

These are **not** in the repository. Deleting is a decision, so it is typed by a
human who has just read the inventory above. `tests/contract/test_no_delete_policy.py`
fails the build if any of this is committed as live code.

Delete one agent version:

```python
from fsi_workshop.foundry_agents import project_client

with project_client() as p:
    p.agents.delete_version(agent_name="fsiws-nb34-tools", agent_version="1", force=True)
```

Delete an agent and all of its versions:

```python
with project_client() as p:
    p.agents.delete(agent_name="fsiws-nb34-tools")
```

Delete the hosted agents (do these two):

```python
with project_client() as p:
    p.agents.delete(agent_name="fsiws-hosted-analyst")
    p.agents.delete(agent_name="fsiws-hosted-agent-sdk")
```

Delete a toolbox:

```python
with project_client() as p:
    p.toolboxes.delete("fsiws-claude-toolbox")
```

Legacy assistants from notebook 34's incompatibility demo use the other API entirely:

```python
with project_client() as p:
    oai = p.get_openai_client()
    for a in oai.beta.assistants.list().data:
        if a.name and a.name.startswith("fsiws-assistants-probe"):
            oai.beta.assistants.delete(a.id)
```

## Reclaiming quota: delete is not enough, purge is

Deleting artefacts inside a project does not release model quota. Deleting the
**Foundry account** does not release it either, not immediately: Azure AI Services
accounts are soft-deleted, and a soft-deleted account **holds its TPM allocation for
up to 48 hours**. A teardown done the evening before a delivery is still holding your
capacity when the room arrives, and the symptom is a quota request that appears to
succeed while `preflight` keeps reporting no headroom.

If you tore the environment down and are standing it back up, purge explicitly:

```bash
# 1. What is soft-deleted and still holding quota
az cognitiveservices account list-deleted -o table

# 2. Purge it - this is irreversible
az cognitiveservices account purge \
  --name <account-name> \
  --resource-group <resource-group> \
  --location <region>
```

If the environment was provisioned with `azd`, tear it down with the purge in one step:

```bash
azd down --force --purge
```

REJECTED: telling facilitators to "just request more quota" when preflight fails after
a teardown, because the quota is not missing - it is held by an account they think they
already deleted, and a quota request takes days while a purge takes minutes.

Purge the day you tear down, not the day you rebuild. This is also a T-1 checklist item
in [the facilitator guide](../facilitator/README.md).

## Claude and Foundry probe inventory (T6, T7, T9)

The AgentBus probe tasks created these on `<your-foundry-resource>` / `<project>`
on 2026-12-14 and 2026-12-15. T6's Haiku deployment, `fsiws-claude-haiku-5-5`,
is in the delivery table above. Evidence:
[T7 SDK probe](../probes/foundry-sdk-2-12.md) and the
[T9 probe index](../probes/2026-12-15-claude-foundry-probes.md). Exact resource
IDs, request IDs and role-assignment IDs stay in the ignored `.artifacts/t7/`
and `.artifacts/t9/` receipts.

| Artifact | Exact name | Owner and retention / cost |
| --- | --- | --- |
| Skill (failed) | `fsiws-fraud-triage-procedure` | T7. GA inline upload returned the package-storage 403; GET returns 409 `Creating` with no readable version. Inert, reserves the name; see the leftovers below |
| Skill (failed) | `fsiws-fraud-triage-upload-probe` | T7. Multipart ZIP upload, same 403 and 409 `Creating` |
| Toolbox | `fsiws-claude-toolbox` | T7. Version 1, default 1, `purpose=fsi-workshop`; no idle cost |
| Prompt agent | `fsiws-t7-sdk-probe` | T7. Version 1 on Sonnet 5.5, endpoint pinned to version 1; no idle cost |
| Toolbox | `fsiws-t7-tool-search` | T7. Version 1, code interpreter plus tool search. T9's `fsiws-t9-toolbox-mcp` connection targets it, so retire them together |
| Model deployment | `fsiws-gpt-judge` | T9. gpt-5.5 `2026-04-24`, Global Standard capacity 50 since T111, no auto-upgrade, tag `purpose=fsi-workshop`. Pay-per-token. Shared by evaluation, memory and control agents |
| Project connections | `fsiws-t9-toolbox-mcp` (`RemoteTool`), `fsiws-t9-a2a` (`RemoteA2A`) | T9. `UserEntraToken`, audience `https://ai.azure.com`, purpose metadata; no stored secret |
| Prompt agents | `fsiws-t9-toolbox-agent`, `fsiws-t9-toolbox-gpt-control`, `fsiws-t9-a2a-target`, `fsiws-t9-a2a-caller`, `fsiws-t9-memory-agent`, `fsiws-t9-memory-agent-sonnet`, `fsiws-t9-memory-gpt-control`, `fsiws-t9-eval-target` | T9. Version 1 each; no idle cost. `fsiws-t9-a2a-target` has incoming A2A enabled; Foundry keeps its A2A tasks and contexts for 60 days |
| Memory store | `fsiws-t9-memory` | T9. Chat model `fsiws-gpt-judge`, embedding model `text-embedding-3-large`; two synthetic memory items (from the 08:07 and 10:12 runs) in scope `fsiws-t9-synthetic-analyst`, item TTL one hour. The TTL does not remove the store |
| Evaluations | `fsiws-t9-eval-targets`, `fsiws-t9-redteam`; taxonomy `fsiws-t9-redteam-taxonomy` | T9. Control-plane records; all four runs failed at project storage, so no scored results exist |
| Hosted agent | `fsiws-t9-rai-default` | T9. Version 1 active, Claude Haiku 5.5, `rai_config` = `Microsoft.DefaultV2`. Compute is billed while a session is active, then the session idles out |
| Role assignment | Foundry User for the identity of `fsiws-t9-rai-default`, scope: the Foundry account | T9. One new assignment. Remove only this assignment, by its recorded ID, when the agent is retired; keep every other assignment |
| AIServices account | `<fsiws-router-account>` (exact name in `.artifacts/t9/p01b-router-isolated/`) | T9. Isolated model-router probe account, `eastus2`, S0, Entra only, `purpose=fsi-workshop`. No deployments (both were rejected), so no usage charge; remove when the router probe is abandoned or rerun elsewhere |
| Local only | `.artifacts/t9/` (receipts, `copilot-env/`, `copilot-base/`, `uv-cache/`) and the Copilot runtime cache under `%LOCALAPPDATA%\copilot-sdk\` | T9. Receipts carry real identifiers; review before sharing |

Not created, so nothing to remove: the Copilot harness agents (403), the
`fsiws-t9-rai-dangling` hosted agent (rejected at creation) and the version-1
Claude and router deployments on the isolated account (rejected).

### Restore the judge capacity after notebook 53

On 17 December 2026 the on-demand Insights analysis hit `TooManyRequests`.
T111 increased only `fsiws-gpt-judge` from 10 units (10 RPM and 10,000 TPM)
to 50 units (50 RPM and 50,000 TPM). The deployment readback showed
`Succeeded`. East US 2 usage of `OpenAI.GlobalStandard.gpt-5.5` rose from
20 to 60 of 1,000 units. The deployment holds quota while idle and bills
per token. The pinned Insights API has no concurrency setting.

To undo the change when parallel evaluations are over, open the deployment
in the workshop Foundry account and confirm the model and version above,
`NoAutoUpgrade`, `Microsoft.DefaultV2`, the workshop tag and capacity 50.
If these still match, edit only the capacity to 10 units and save. Read the
deployment back and verify `Succeeded`, 10 RPM and 10,000 TPM. Keep the
shared deployment in place. Private ARM evidence and the original capacity
payload are in `.artifacts/t111/{arm-before,readback50-1,restore10}.json`.

## Known un-cleanable leftovers

Be aware of these before you go looking for them.

- **Unused notebook 35 connection.** See [the failed removals and scoped retry](#retained-connection-awaiting-cleanup) for `fsiws-nb35-fraud-mcp`.
- **Skills stuck in `Creating`.** The 17 December 2026 check used a list
  filtered to `fsiws-`. At 07:17 UTC, GET returned HTTP 409 `Creating`
  and the version lists were empty for
  `fsiws-fraud-triage-procedure`, `fsiws-fraud-triage-upload-probe` and
  `fsiws-nb39-credit-memo`. The [upload probes](../probes/tools-mcp-skills.md)
  recorded HTTP 403 when the linked storage account denied the packages.
  These registrations reserve their names and have no idle compute charge.
  Retain them and preserve the request IDs for the storage owner and Azure support.
  The [network review](skills-prerequisites.md) changed no Azure settings
  and created no test skill. There is nothing to undo from that review.

  The [16 December inventory](#inventory-on-16-december-2026) also found
  `fsi-fraud-triage-procedure`, bringing that day's count to four. Earlier
  workshop runs recorded `probe-skill-1`, `probe-skill-2`, `probe-skill-3`
  and `probe-skill-shape`. The 17 December filter excluded all five older
  names, so their current status is unknown.

  Before cleanup, run `python scripts/provision_foundry_agents.py --all`
  and read the `skills:` line. Verify ownership against the project receipts.
  Leave other teams' skills alone, including `credit-risk-assessment` and
  `regulatory-guidance`.

- **Agent identities and their role assignments.** Each hosted agent gets its own
  platform-created Entra identity - two agents means two identities, each needing
  its own `Foundry User` (or `Cognitive Services User`) assignment on the AI account.
  After deleting an agent, explicitly verify identity and role-assignment cleanup.
  Run `az role assignment list --scope <account-id>` and remove orphaned principal
  IDs that no longer resolve to a name.

## Recommended routine

### Tools, MCP and skills pillar inventory

The locations below use `<your-foundry-resource>` / `<project>`. T15's dated
[validation receipt](../probes/tools-mcp-skills.md) distinguishes attempted,
created and not-yet-created artifacts. Names are stable across repeated runs;
do not make a new name merely to bypass a failed skill upload.

| Artifact | Exact name or local path | Owner and retention / cost |
| --- | --- | --- |
| Toolbox and immutable versions | `fsiws-nb38-meridian-toolbox` | Facilitator; purpose=fsi-workshop; baseline and tool-search revision retained for review; no toolbox idle compute charge |
| Automatic code-interpreter session | Service-assigned session opened by `fsiws-nb38-meridian-toolbox` | Facilitator; retain the execution receipt and check the region's session meter; this is separate from model token cost |
| Credit procedure skill | `<original-project>/fsiws-nb39-credit-memo` and `<skills-project>/fsiws-nb39-credit-memo` | Storage denied both uploads (403). The [separate project probe](../probes/skills-environment.md) dates to 15 December. The 17 December check confirmed 409 `Creating` and zero versions in the original project. Retain both registrations. |
| SAR procedure skill | `fsiws-nb39-sar-narrative` | GET returned 404 in the original project on 17 December. Nothing to remove there. |
| Skills toolbox and immutable versions | `fsiws-nb39-procedures` | The 17 December network review created none. The [basic project](#notebook-39-basic-project) has separate skills and toolbox versions 1 and 2. |
| Local MCP audit and subprocess diagnostics | `.artifacts/nb40/<run-id>/` | Learner; Public synthetic data only; no listener or cloud server remains after the stdio context closes |
| Executed notebooks / raw probe receipts | `.artifacts/executed/`, `.artifacts/t15/` | Facilitator; ignored local evidence, review identifiers before sharing |
| Additive Skills project | `<skills-project>` on `<your-foundry-resource>` | Facilitator; purpose=fsi-workshop. Created for the bounded storage experiment; retain until review, then remove only this new project by its private receipt ID |
| Additive Skills storage account and service-created private container | `<fsiws-storage-account>` / `<service-created-container>` | Facilitator; purpose=fsi-workshop; Standard LRS, Hot. PUT requested public network Enabled, but first/final GET reported Disabled; anonymous/shared-key access disabled. Container timestamp 2026-12-15 05:25:46 UTC. Storage charges may apply; retain until review |
| AAD project storage connection | `<skills-project>/fsiws-skills-storage` | Facilitator; purpose metadata=fsi-workshop; references only the new storage account. Remove only this new connection with its project after review |
| Two new Blob Data Contributor role assignments | Scope: `<fsiws-storage-account>`; principals: new Skills project MI and mapped Foundry account MI | Facilitator; exact assignment IDs are in `.artifacts/t15/skills-environment/receipt.json`. Remove only these two grants after the experiment; retain existing assignments |
| Capability host creation attempt | `<skills-project>/capabilityHosts/<skills-host>` | HTTP 400 rejected partial connection configuration; final exact-resource GET returned 404. No host exists to remove |

Retain these artifacts until the evidence review is complete. Any later removal
is an explicit owner decision for the exact artifact; the notebooks perform no
deletion and do not modify an existing project's storage configuration.

After a delivery:

1. Run `python scripts/provision_foundry_agents.py --all` and verify ownership
   of agents, skills and toolboxes against the creation receipts.
2. `python scripts/deploy_hosted_agent.py --status` - see which hosted agents exist
   and how many versions each has. Read-only.
3. Decide whether to retain `fsiws-hosted-analyst` and `fsiws-hosted-agent-sdk`.
   Registered but unserved agents have no managed-hosting compute charge after the
   idle timeout. Delete only for explicit ownership, retention, or hygiene reasons.
4. Leave the prompt agents and the toolbox if the same project runs the workshop
   again. Provisioning is idempotent and will reuse them.
5. Check the notebook 34 agent versions and `fsiws-nb35-grounded-fraud` individually before retiring unused versions.
   They are free to keep. The same applies to any `fsi-lab22-*` or `fsi-lab23-*` agents left
   over from deliveries that ran before the renumbering - they are inert, and clearing them is
   the one piece of housekeeping worth doing when a project has hosted several workshops.
6. Remove only the `probe-*` agents you confirmed were workshop development
   leftovers. Leave anything with uncertain ownership in place.

Delete by the names step 1 printed, one at a time. Do not write a loop over a
prefix - in a project that also held 60 agents belonging to someone else, a
prefix that looked safe when you typed it is the failure mode this whole page
exists to prevent.

### Notebook 39 basic project

**Retain for delivery.** On 18 December 2026 the facilitator created the
East US 2 S0 account `fsiws-skills-1218kd`, project `fsiws-skills-lab39`
and one Foundry User assignment for the delivery identity at account scope.
The project holds versions 1 and 2 of `fsiws-nb39-credit-memo`,
`fsiws-nb39-sar-narrative` and `fsiws-nb39-procedures`. Toolbox version 2
is the default. The disposable check skill was removed and returned 404.
No hosted compute, extra model quota or customer storage was provisioned.
The [cost model](cost-model.md#notebook-39-basic-setup) separates usage charges.

The facilitator keeps the ARM IDs, grant ID and endpoint in the private
creation receipt (`.artifacts/t115/infra.json` for this delivery). Never
delete the shared resource group, shared inference deployment or any
original project registration. In another delivery use its own receipt.
If other owners have added anything, stop and reconcile ownership first.

**Retirement order after retention ends**

1. Open the basic project in Foundry. Confirm both procedure names, toolbox
   pins and version lists against the retained inventory and the private
   `mcp.json` and `mcp-v2.json` receipts. Delete only
   `fsiws-nb39-procedures` with both versions, then
   `fsiws-nb39-credit-memo` and `fsiws-nb39-sar-narrative` with their
   versions. With the Projects 2.12 SDK, `toolboxes.delete(name)` and
   `skills.delete(name)` each remove the named object and its versions.
   Confirm all three exact lookups return 404.
2. From the repository root, verify the recorded scope and the grant's
   principal. This PowerShell block is read-only. Stop on any mismatch.

   ```powershell
   $r = Get-Content -Raw -LiteralPath .artifacts/t115/infra.json | ConvertFrom-Json
   $sub = $env:AZURE_SUBSCRIPTION_ID
   $account = $r.account.name
   $group = ($r.account_id -split '/')[4]
   $scope = "/subscriptions/$sub/resourceGroups/$group/providers/Microsoft.CognitiveServices/accounts/$account"
   if ($account -ne 'fsiws-skills-1218kd' -or $r.account_id -ne $scope -or
       $r.project_id -ne "$scope/projects/fsiws-skills-lab39" -or
       $r.assignment_id -ne "$scope/providers/Microsoft.Authorization/roleAssignments/$($r.role.name)") {
       throw 'Unexpected scope. Stop retirement.'
   }
   $a = az resource show --ids $r.account_id --api-version 2025-06-01 --subscription $sub -o json | ConvertFrom-Json
   if ($LASTEXITCODE -or $a.id -ne $scope -or $a.tags.purpose -ne 'fsi-workshop' -or
       $a.location -ne 'eastus2') { throw 'Account mismatch' }
   $p = az resource show --ids $r.project_id --api-version 2025-06-01 --subscription $sub -o json | ConvertFrom-Json
   if ($LASTEXITCODE -or $p.id -ne $r.project_id -or $p.tags.purpose -ne 'fsi-workshop') {
       throw 'Project mismatch'
   }
   $grant = az rest --method get --url "https://management.azure.com$($r.assignment_id)?api-version=2022-04-01" --subscription $sub -o json | ConvertFrom-Json
   if ($LASTEXITCODE -or $grant.id -ne $r.assignment_id -or $grant.properties.scope -ne $scope -or
       $grant.properties.principalId -ne $r.role.properties.principalId -or
       $grant.properties.roleDefinitionId -ne $r.role.properties.roleDefinitionId) {
       throw 'Assignment mismatch'
   }
   ```

3. Delete the basic project. Wait for its exact GET to return 404, then remove
   only the journalled role assignment. Remove the dedicated account last.
   Run each command separately and stop on error.

   ```powershell
   az resource delete --ids $r.project_id --api-version 2025-06-01 --subscription $sub
   az role assignment delete --ids $r.assignment_id --subscription $sub
   az cognitiveservices account delete --name $account --resource-group $group --subscription $sub
   ```

4. Confirm soft deletion in East US 2. **Purge is irreversible.** After
   checking the name and group again, purge only this account to release
   its name and any retained quota. Confirm it disappears from the deleted list.

   ```powershell
   az cognitiveservices account list-deleted --subscription $sub --query "[?name=='$account']"
   az cognitiveservices account purge --name $account --resource-group $group --location eastus2 --subscription $sub
   az cognitiveservices account list-deleted --subscription $sub --query "[?name=='$account']"
   ```

## Evaluation and observability inventory (53-56)

The facilitator owns retention of these exact naming patterns. Inventory is not
proof that a cloud object was created; consult the private operation receipt and
its status. Existing telemetry connections and judge deployments are reused
read-only and must not be retired as part of these labs.

| Artifact | Name or naming rule | Retention and cost notes |
| --- | --- | --- |
| External agent and versions | `fsiws-trace-<20-hex-run-id>` | Notebook 53 registration receipt under `.artifacts/evaluate/` holds the exact name, ID and version |
| Insights monitor and run | Monitor attached to that exact external agent; returned run and operation IDs | Monitor is disabled; one on-demand run. Resume from saved IDs; do not submit again after an uncertain timeout |
| Telemetry | Trace ID in the connected Application Insights resource | Retention/ingestion can continue billing; the shared connection is not changed |
| Dedicated telemetry fallback | `fsiws-appi` and its additive project connection, absent from the workshop listings on 2026-12-16 | Record exact resource/workspace/connection IDs privately before use; retain for inspection. No existing resource is replaced |
| Cloud safety rubric | `fsiws-eval54-safety-<run>` and its version | Present only when notebook 54's cloud mode creates it; local evaluators do not create a project rubric |
| Cloud evaluation definitions and runs | `fsiws-eval54-<label>-<run>` and `<definition-name>-run` | Exact IDs retained in `.artifacts/nb54/`; service-managed judge billing is separate from the Claude guard |
| Cloud red-team target | `fsiws-redteam55-agent-<run>` and its version | No tools; retain exact version for the assessed target |
| Cloud red-team taxonomy, evaluation and run | `fsiws-redteam55-taxonomy-<run>`, `fsiws-redteam55-eval-<run>`, `fsiws-redteam55-run-<run>` | Only cloud mode creates these; `.artifacts/nb55/` records the IDs and any pre-target storage failure |
| Local callback scan | `fsiws-redteam55-local-<run>`; `.artifacts/nb55/` | Local output with raw generated attacks; no portal upload. Retain diagnostic failures separately from scored refusals |
| Optimizer inputs and operation | `fsiws-release56-<run>` agent; `-train` dataset and `-rubric` evaluator; returned optimizer job ID | `.artifacts/56-release-gate/` records exact versions and submission intent. Held-out cases are never uploaded to training |
| Local release comparison | `.artifacts/56-release-gate/local/` | Authored proposal is explicitly distinguished from optimizer output; absence of optimizer provenance permanently holds this comparison |
| Local evidence | `.artifacts/evaluate/`, `.artifacts/nb54/`, `.artifacts/nb55/`, `.artifacts/56-release-gate/` | Synthetic outputs, request/operation IDs and human review packet remain gitignored; local cleanup is an explicit owner action |

**Notebook 53 telemetry grant, 17 December 2026.** The signed-in workshop
user could read logs but lacked `Microsoft.Insights/Telemetry/Write`. Public
ingestion was enabled. The component response omitted `DisableLocalAuth`.
The workshop kept Entra authentication and left network settings, policy,
the project connection and existing grants unchanged.

The facilitator added **Monitoring Metrics Publisher** on the connected
Application Insights component only. The assignment ID is
`98a433d9-a429-5d1e-82bf-96bedeb31c7d`. The private receipt
`.artifacts/t109/grant-20261217T135423Z.json` records the full resource ID,
principal, creation and readback. Retain the grant through the workshop.
After the last run, use the same component ID as notebook 53 to remove just
this assignment. Check the displayed scope, role and principal against the
receipt before running the delete command.

```powershell
$grant = Get-Content -Raw .artifacts/t109/grant-20261217T135423Z.json | ConvertFrom-Json
$id = "$env:APP_INSIGHTS_RESOURCE_ID/providers/Microsoft.Authorization/roleAssignments/98a433d9-a429-5d1e-82bf-96bedeb31c7d"
if (!$grant.confirmed -or $id -ne $grant.assignmentId) { throw "Check the workshop component and receipt" }
az role assignment list --scope $env:APP_INSIGHTS_RESOURCE_ID --query "[?name=='98a433d9-a429-5d1e-82bf-96bedeb31c7d'].{scope:scope,role:roleDefinitionName,principal:principalId}"
az role assignment delete --ids $id
```

Cloud evaluation and red-team probes in the validation tenant failed at project
storage before target invocation. Their earlier probe resources are tracked in
their own rows; these lab patterns must not be mistaken for completed runs.

## Hosted and voice lab inventory (49-52)

These are the exact naming rules in the T18 implementation. A row documents
what a run can create; it is **not** a claim that provisioning succeeded. Confirm
the matching private receipt before any manual action. The facilitator owns
retention and retirement of these new objects. Existing project objects stay
outside this inventory.

| Artifact | Name or naming rule | Retention and cost notes |
| --- | --- | --- |
| Hosted variants | `fsiws-nb49-<audit-or-enforced-or-dangling>-<run-key>` and immutable versions | New isolated identities only; retain deployment/attachment readback and stop invoking after validation; warm compute has a separate meter |
| RAI policies | `fsiws-nb49-<audit-or-enforced>-<payload-hash>` | Additive scoped policies; retain original-policy snapshots and exact IDs. Retire only after their lab agents; never change shared existing policy |
| Toolbox | `fsiws-nb49-toolbox` and immutable version | Fixed arithmetic interpreter; record version and session usage; no arbitrary model code |
| Role assignments | Deterministic UUID derived from account scope, new principal and Foundry User role | Exact assignment IDs in the private journal; account-scope access belongs only to each new lab identity |
| Hosted journal and stage | `.artifacts/nb49/hosted-live.json` and private runtime stages | Raw operation IDs, definition/pricing data and deployment logs; inspect before retrying any external operation |
| Routine | `fsiws-nb50-<first-16-hex-SHA256-of-agent-name-plus-payload>` | Retain disabled. The receipt must show `enabled: false` after the bounded manual dispatch; inspect the exact object after a killed process before retrying. No payment is released |
| Pending review | `.artifacts/nb50/pending/<SHA256-of-payload>.json` | Local untrusted draft, snapshot hash and host-owned pending status. The in-memory decision fixture does not change this evidence |
| Routine receipts | `.artifacts/nb50/routine-before.json`, `dispatch.json`, `receipt.json` | Private identifiers and reserved-versus-measured cost. Keep until the reviewer verifies the dispatch and disabled state |
| Memory store | `fsiws-case-memory-51` | Created only when absent with the requested definition; GPT chat and embedding charges are distinct from Claude. One-hour item TTL does not remove the store or cap cost |
| Durable case evidence | `.artifacts/nb51/` | Local single-writer case journal, intent IDs, update IDs and results. Retain uncertain operations for reconciliation; never replay them blindly |
| Voice agent | `fsiws-nb52-cascaded-claude` and its immutable versions | Purpose `fsi-workshop`; retained for inspection. No telephone number is provisioned. Voice recognition, synthesis and Claude inference have separate meters |
| Voice evidence | `.artifacts/nb52/caller.wav`, `unverified.wav`, `receipt.json` | Public synthetic input/output audio and transcript. A supplied input file may live elsewhere under `.artifacts/`. `store=False` disables requested server conversation persistence; it does not remove the agent |

Notebook 50 reuses the new notebook 49 hosted target. Retiring its routine must
not remove that target or any account-level role assignment used by another lab.

**Validation run record, 2026-12-17 (T101 rows 49-50).** Everything these rows
created in `kd-foundry`/`proj-kd` has been retired: everything listed below except
the toolbox right after row 50, and the toolbox at 13:12 UTC. The routine, hosted
agents and RAI policies were read back as absent right after deletion
(`ResourceNotFoundError` or HTTP 404). For the five role assignments, the
deletion record shows only a successful DELETE (HTTP 200). Their absence was
confirmed separately by a read-only GET that returned 404 for each of the five
IDs at 12:44 UTC (`readback-r6.json`):
- Routine `fsiws-nb50-095742f8c8f01c81`.
- Hosted agents `fsiws-nb49-audit-121c42a8ce42` and `fsiws-nb49-enforced-121c42a8ce42`,
  plus the superseded `-bc85de219659` pair. These were deleted with `force=true`,
  because idle sessions block a plain delete.
- The notebook 36 baseline `fsiws-hosted-analyst`, redeployed for the regression check.
- Foundry User assignments `0f670647-…`, `cf9ebde6-…`, `e2c14d0f-…`, `ae264684-…`
  and `bbef1b79-…`. Each was revoked only after its principal id matched the journal.
- RAI policies `fsiws-nb49-audit-797a6b706309` and `fsiws-nb49-enforced-71476088eda1`,
  removed after their agents.
- Toolbox `fsiws-nb49-toolbox` v1, created by row 49's preparation at 08:25:15 UTC.
  It was kept at first (the 10:30 UTC cleanup record lists it as kept) and retired
  at 13:12 UTC: before deletion its only version was v1 with that creation time, and
  none of the 120 agents in the project referenced it. Deleting v1 removed the
  toolbox, and a readback returned `ResourceNotFoundError` (404).

The Dangling variant was rejected at creation (HTTP 400), so nothing exists for it.
Private evidence: `.artifacts/t24/phase2/live/cleanup-49-50.json`,
`retire-49-bc85.json`, `readback-r6.json` and `retire-nb49-toolbox.json`.

**Validation run record, 2026-12-17 (T101 rows 51-52).** The memory store
`fsiws-case-memory-51`, which row 51 created because it was absent, was deleted
after the run. The voice agent `fsiws-nb52-cascaded-claude`, created by row 52,
was deleted with all of its versions. Both were confirmed absent by readback
(404). Private evidence: `.artifacts/t24/phase2/live/cleanup-51.json` and
`cleanup-52.json`.

**Validation run record, 2026-12-17 (T101 row 53).** The external agent
registration (named `fsiws-trace-<20-hex-run-id>`; the exact name is in the private
receipt) was deleted after the run and confirmed absent (404). The run stopped before the Insights monitor was created.
Private evidence: `.artifacts/t24/phase2/live/cleanup-53.json`.

**Validation run record, 2026-12-17 (T101 re-runs of rows 38, 51, 52 and 53).**
After each one-time re-run, the run's resources were removed. Row 38: toolbox
versions 5 and 6 of `fsiws-nb38-meridian-toolbox` were deleted and its default
restored to version 2 (versions 1-2 kept). Row 51: the memory store
`fsiws-case-memory-51` was deleted. Row 52: the voice agent
`fsiws-nb52-cascaded-claude` was deleted. Row 53: the run's external agent registration
(`fsiws-trace-<20-hex-run-id>`) was deleted. Rows 38 and 51 were read back
right after deletion (`cleanup-38-J841.json`, `cleanup-51-J843.json`). The row 52
and row 53 records (`cleanup-52-J845.json`, `cleanup-53-J846.json`) show only
successful delete calls. A separate read-only readback at 12:44 UTC got
`not_found` for both agents (`readback-r6.json`). All of this private evidence is
under `.artifacts/t24/phase2/live/`.

**Validation run record, 2026-12-17 (T101 re-runs of rows 38, 53 and 62 after
T109 round 2).** Row 38: toolbox versions 7 and 8 of
`fsiws-nb38-meridian-toolbox` were deleted and its default restored to version 2
(versions 1-2 kept); a list readback right after deletion showed only versions 2
and 1 (`cleanup-38-J869.json`). Row 53: the run's disabled Insights monitor
(`monitor_<32-hex>`; its one on-demand run had already failed on the service
side) and its external agent registration (`fsiws-trace-<20-hex-run-id>`) were
deleted; a readback returned 404 for
both (`cleanup-53-J870.json`). The run's synthetic telemetry stays in the
project's Application Insights under its retention policy. Row 62 creates no
Azure resources. All of this private evidence is under
`.artifacts/t24/phase2/live/`.

**Follow-up on 17 December 2026 (T111, commit `29fa31f`).** Notebook 53
completed one on-demand analysis. After checking the target, judge and
terminal result, the workshop team deleted the disabled monitor and its
unique external registration. Both GET requests returned 404. The existing
Application Insights retention policy still applies to synthetic telemetry.
The shared judge remains at [50 units](#restore-the-judge-capacity-after-notebook-53).
Notebook 62 created no cloud resource. The examiner pack and board export
were archived and verified by SHA-256, then removed from the isolated
runtime and confirmed absent. No board import took place. Private readbacks
are in `.artifacts/t111/53/cleanup.json` and `.artifacts/t111/62/cleanup.json`.

## Agent Framework and workflows inventory (45-48)

| Artifact | Name or naming rule | Retention and cost notes |
| --- | --- | --- |
| Notebook 45 agent and session | None in Azure: the `meridian-loan-policy` agent and its `AgentSession` live only in the kernel's memory | Nothing to clean up; Claude tokens are the only cost (see the run sheet) |
| Notebook 46 workflow checkpoints | `.artifacts/46-aml-sar/{template,claude,probe}-<UTC stamp>/*.json` (FileCheckpointStorage) | Gitignored; holds the synthetic evidence pack and SAR draft. Each run writes a new timestamped subfolder (no code deletes anything); delete the folder by hand after the session. Real SAR material would need access control and a retention rule |
| Probe receipts | `.artifacts/t17/p15-agent-framework-<timestamp>.json`, `.artifacts/t17/p16-aml-workflow-<timestamp>.json` | Gitignored; carries model, token counts and answers; local cleanup is an explicit owner action |

### Claude advanced inventory (37)

Notebook 37 creates no Azure resources. Its message threads are held by the Claude service, not by your Foundry project: there is no API to list, read or delete one, and the service removes each thread at most one hour after its last use.

| Artifact | Created by | Owner / disposition |
|---|---|---|
| Server-held message thread (one per run, two turns) | Notebook 37 step 7 | Claude service; expires on its own (5 minutes idle, deleted within 1 hour); nothing to clean up |
| `.artifacts/t12/probe_nb37.py`, `.artifacts/t12/probe_nb37.json` | T12 feature probe | Gitignored; raw probe output may name the deployment; local cleanup is an explicit owner action |
| `.artifacts/executed/10-claude-advanced/37-long-running-claude.ipynb` | Notebook runner | Facilitator; raw output stays local and is never published |

### T21 operate and cost

Notebooks 60 and 61 create no Azure resources, deployments, gateways or budgets. Existing deployments remain owned by the environment owner. The router experiment does not submit provider attestation.

The separate 2026-12-15 21:41 UTC validation preflight stopped at exhausted
router quota in four checked regions. It created no account or deployment,
submitted no attestation and made no model request; resource cleanup was not needed.

| Artifact | Created by | Owner / disposition |
|---|---|---|
| `.artifacts/60-cost-per-case/receipt.json` | Notebook 60 | Learner; retain local cost and constraint evidence, manually remove after review if no longer needed |
| `.artifacts/61-resilience/receipt.json` | Notebook 61 | Learner; retain labelled injected-policy and live-usage evidence |
| `.artifacts/t21/router-attempt-20261215/` | Bounded validation probe | Facilitator; retain private quota responses and credential-route receipts locally; no cloud resource remains from this attempt |
| `.artifacts/executed/17-operate-and-cost/60-claude-router-cost-per-case.ipynb` | Notebook runner | Facilitator; raw output stays local and is never published |
| `.artifacts/executed/17-operate-and-cost/61-quota-resilience-fallback.ipynb` | Notebook runner | Facilitator; raw output stays local and is never published |

### Secure and govern inventory (57-58)

Notebook 57 creates no Azure resources. Notebook 58 creates, only with `APPLY_POLICY = True` (or by the facilitator once for the room), one dedicated resource group and one Audit-only policy assignment. Neither has a running cost. Never widen the scope or change the effect to Deny.

| Artifact | Observed state or location | Owner and disposition |
| --- | --- | --- |
| `fsiws-approved-models-audit` | Present on 2026-12-16 with effect `Audit` in the dedicated governance group | The facilitator retains the assignment for inspection. Keep the scope limited to this lab. |
| Dedicated governance group | Present on 2026-12-16 with no ARM resources in its resource list | The facilitator checks the separate policy listing before making any retention decision. |
| Notebook 57 evidence | `.artifacts/57-runtime-policy/` | Learners keep the local synthetic cases and receipts for the debrief. |
| Isolated governance environment | `governance/` or the local governance virtual environment | Learners manage their local installation separately from the workshop environment. |

### Capstone and final cleanup (62)

Notebook 62 creates no Azure resources, deployments, agents, indexes or budgets. It reuses the earlier labs' helpers and only reports which of their local receipts exist. This is the **final cleanup inventory**: the last notebook's "Finish and clean up" link points here, so walk every section of this page for the labs you ran, then the [recommended routine](#recommended-routine) and [reclaiming quota](#reclaiming-quota-delete-is-not-enough-purge-is).

| Artifact | Created by | Owner / disposition |
|---|---|---|
| `.artifacts/62-capstone/examiner-pack.json` | Notebook 62 step 7 | Learner; synthetic evidence pack with section digests, local and gitignored; remove after the debrief |
| `.artifacts/62-capstone/board-import.json` | Notebook 62 step 8 | Learner; import into the board, then remove; the board's own clear-data control removes the browser copy |
| `.artifacts/executed/18-capstone/62-front-door-to-examiner.ipynb` | Notebook runner | Facilitator; raw output stays local and is never published |

## Inventory on 17 December 2026

Read-only listings from 17:14 to 17:19 UTC confirmed six workshop resources
in the mapped group and none in the governance group. The earlier group label
in the brief matched no group. The listings left all resources in place.

| Scope | Current observation | Delivery decision |
| --- | --- | --- |
| Shared Foundry account and project | Two Opus, one Sonnet and one Haiku deployment on Claude 5.5 version 2, plus a GPT-5.5 judge on version 2026-04-24 | Retain the shared services. Review token consumption and active hosted sessions separately. |
| Content Understanding | GPT-5.5 version 2026-04-24 and text-embedding-3-large version 1 are present. The GPT deployment is new since the 16 December inventory. | Keep the [notebook 43 resources](#notebook-43-content-understanding) for delivery. Budget for pages, model calls and embeddings. |
| Search, Web IQ and the router test account | Search and Web IQ remain present. The dedicated router account has zero deployments. | Search incurs hourly charges. Check the Web IQ billing association before use. Retain the router account for review. |

Resource lists do not enumerate policy assignments, sessions or agents.
Use the dated cleanup records for the validation runs and the earlier
project inventory for the objects it covered.

## Inventory on 16 December 2026

The facilitator checked the mapped workshop environment with read-only Azure
CLI listings and project API reads. All times below are UTC. The group check
ran from 16:58 to 17:00. It matched the mapped group and one workshop-prefixed
governance group. The earlier group label in the brief did not match a group.
The table counts only workshop resources in the shared group. A registration
does not establish a working service or a running compute session.

| Scope | Observed state | Retention and cost |
| --- | --- | --- |
| Mapped group | Six resources present. The Foundry account and project, Search, Web IQ, Content Understanding and a separate router test account. No dedicated telemetry fallback appeared. | Keep the shared account and project. Search continues to incur hourly charges. The facilitator reviews the dedicated resources after delivery. |
| Governance | Group present with zero resources at 17:00. Separate policy read at 10:55 found one Audit assignment. | Keep the assignment scoped to the lab. An empty resource list does not include policy assignments. |
| Workshop model roles | Two Opus 5.5 deployments, one Sonnet 5.5 and one Haiku 5.5, all version 2. The GPT-5.5 judge was version 2026-04-24. | These are deployment records. Confirm quota and entitlement before a session. Other shared deployments are outside this count. |
| Content Understanding and router accounts | Only `text-embedding-3-large` version 1 remained on the former. The current support deployment was absent. The router test account had no deployments. | The earlier support deployment was already absent after its separate retirement check at 11:01. No resource was changed by these listings. |
| Account access at 10:55 | The Content Understanding, router and shared accounts returned 1, 0 and 33 role assignments respectively. | These counts include shared grants. Use the private assignment IDs to distinguish lab ownership. |

### Project objects and service checks

The project listings at 10:55 included versions. Targeted reads at 11:08
checked the service objects and identity metadata. The afternoon group
listings do not refresh these data-plane results.

| Object | Observed state on 16 December | What to retain or check |
| --- | --- | --- |
| Agents | 37 matching registrations and 47 versions. All four notebook 34 agents and the notebook 35 agent had version 1. The hosted analyst had versions 1–2 and the hosted SDK agent had versions 1–3. | The external trace agent was present. No matching notebook 49, 52, 55 or 56 agent appeared. Check hosted session meters separately. |
| Toolboxes | Four registrations and seven versions. The notebook 35 toolbox had versions 1–3. The notebook 38 toolbox had versions 1–2. The notebook 39 and 49 toolboxes were absent. | Registrations have no idle compute charge. Interpreter sessions are billed separately. |
| Skills | Four registrations and zero readable versions. The inventory matched `fsi-fraud-triage-procedure` and the three `fsiws-` names [checked again on 17 December](#known-un-cleanable-leftovers). The SAR skill was absent. | Retain the failed uploads. A registration alone cannot run a skill. |
| Memory, routines and connections | Probe memory store present, notebook 51 store absent, no matching routines and two matching project connections. | The connections belonged to the toolbox and A2A probes. No notebook 50 routine appeared. |
| Search and analyzers | Policy index, knowledge source and knowledge base present. Historical loan analyzer present, current analyzer absent. | Keep the Search assets with their parent service and retain analysis receipts separately. |
| Web IQ | Billing account, application and service principal present. The temporary credential expired on 2026-12-15 at 06:08:11 UTC. Its metadata remained visible. | Expiry does not remove the identity or billing resource. The check read no secret. |

Exact versions, IDs and ownership receipts stay in the private inventory.
These listings do not cover every service-managed job, telemetry event,
storage object or previous session. Reconcile those against the individual
lab receipts and repeat the inventory after the live run before retiring
anything.

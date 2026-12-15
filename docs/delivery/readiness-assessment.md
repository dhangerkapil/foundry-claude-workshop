# Readiness assessment

`fsi-workshop assess` is the optional, customer-run readiness assessment for
the workshop. It does not change Azure resources or automatically approve
workshop tasks.

## Implementation plan and acceptance evidence (T14)

The implementation follows research section 8.7 and the approved upgrade plan.

| Requirement | Deliverable | Acceptance check |
|---|---|---|
| All 32 RA checks | `src/fsi_workshop/assess.py` | Exactly the research check IDs; missing evidence never passes |
| Read-only, no default inference | Closed operation registry and one HTTP boundary | Contract tests reject writes, arbitrary hosts, redirects and unsafe continuation links |
| Privacy and audit | Local JSON export | No response bodies, access tokens or raw resource identifiers; every attempted API request recorded |
| Workshop and regulated profiles; dry run | `assess` CLI subcommand | Dry run needs no sign-in, credentials or network; regulated posture gaps fail |
| Task and ZT references | Existing catalog `checks` and `zt_refs` | Every RA check mapped; workshop-specific checks do not invent ZT equivalents |
| Board import | Versioned `workshopImport` envelope | All task statuses remain `not-reviewed`; notes at most 1,000 characters |
| Live evidence | Redacted export linked from the review | One run against the mapped account and project, with limitations retained |

Implementation sequence: define the guarded request registry and evaluators;
integrate the command and importer envelope; test adverse and recorded responses;
run the repository gates and a bounded read-only live assessment; request review
with the export and exact test results. No resource provisioning is part of T14.

### Recorded offline validation checkpoint, 2026-12-15

| Check | Recorded result |
|---|---|
| T14 focused tests, job J358 | 105 passed in 5.64 seconds |
| Focused Ruff check | Clean |
| CLI dry run with `--smoke` | 32 `SKIP`, zero API calls; no inference |
| Actual board importer with the generated export | Accepted six pillars; no incoming task status remained after readiness parsing |
| Broad tests on clean HEAD `87a2f5f` plus the T14 changes | 787 passed, 3 failed, 4 skipped. Two failures concern T17 `rmtree` calls; the third is a missing `openai` package in the chosen test environment. These are not reported as a green full-suite result. |
| Repository Ruff | Two S318 findings in T20 code; the repository-wide check is not clean. |
| Generated content and links | All three render checks, notebook build check and notebook lint passed; 571 links checked successfully. |
| Live assessment | Pending. These offline results do not establish Azure service behavior or complete T14 acceptance. |

## Run the assessment

Run from this repository's configured Python environment and signed-in Azure
CLI. Select the tenant and subscription explicitly; the assessment uses
`AzureCliCredential` to select the subscription and never changes the CLI's
default subscription. Azure CLI rejects a combined tenant/subscription token
request, so the assessment checks the returned token's `tid` claim locally
against the requested tenant before using it. A mismatch leaves authentication
unavailable. It does not accept API keys or a user-supplied endpoint URL.

```bash
fsi-workshop assess \
  --tenant <tenant-id> \
  --subscription <subscription-id> \
  --resource-group <resource-group> \
  --account <your-foundry-resource> \
  --project <project> \
  --profile workshop \
  --json-out agentic-readiness.json
```

First add `--dry-run` to check the command and export format without signing in,
acquiring credentials, or making network calls. A dry run exports all 32 checks
as `SKIP`; it is not environment evidence. The checkout must include
`catalog/tasks/`, which supplies the task and Zero Trust references.

| Option | Purpose |
|---|---|
| `--subscription` | Target Azure subscription UUID; pass it explicitly. |
| `--resource-group` | Resource group containing the Foundry account and the optional named resources below. |
| `--account` | Foundry account name, not its endpoint URL. |
| `--project` | Project name under that account. |
| `--tenant` | Expected tenant UUID, checked locally against the token acquired for the selected subscription; pass it explicitly. |
| `--principal-id` | Optional Entra object UUID for the human RBAC check. This is not an email address, application/client ID, or display name. |
| `--search` | Optional Azure AI Search service name in the target resource group. |
| `--search-index` | Optional index name on `--search`; reads its schema, not indexed documents. |
| `--vault` | Optional Key Vault name in the target resource group; reads resource settings, not secrets. |
| `--workspace` | Optional Log Analytics workspace resource name in the target resource group, used to list Sentinel connector metadata. |
| `--workspace-id` | Optional Log Analytics workspace/customer UUID, used for the fixed aggregate trace query. This differs from the workspace's Azure resource ID and resource name. |
| `--profile workshop\|regulated` | `workshop` reports selected posture gaps as `WARN`; `regulated` raises those gaps to `FAIL`. Neither profile certifies compliance. |
| `--dry-run` | No credential acquisition, service requests, or inference, including when combined with `--smoke`. |
| `--smoke` | Opt into one billable Haiku inference request, described below. |
| `--json-out` | Local output file path; defaults to `agentic-readiness.json`. Review this file before sharing it. |
| `--auth-timeout` | Azure CLI credential timeout in seconds, from 1 to 900; defaults to 60. Raising it does not enable retries or inference. |

If omitted, the core target fields can come from the local environment loaded
by the CLI: `AZURE_SUBSCRIPTION_ID`, `AZURE_TENANT_ID`,
`AZURE_RESOURCE_GROUP`, `ANTHROPIC_FOUNDRY_RESOURCE`, and the project name from
`FOUNDRY_PROJECT_ENDPOINT`. The explicit example above makes the intended
scope reviewable before the command runs.

Optional inputs are not discovered by scanning unrelated resources. When a
required optional scope is absent, its check reports `MANUAL`. For example,
omitting `--search-index` leaves the permission-filter check manual, and
omitting `--workspace-id` leaves the trace query manual. Without
`--principal-id`, the human inference grant cannot be established. The runtime
RBAC check enumerates agent versions in the named project and reads each hosted
version's `instance_identity.principal_id`. It checks for a direct,
unconditional Foundry User grant at the account scope for every observed
runtime identity. An observed hosted version without that grant is a `FAIL`;
groups, inherited roles and conditional assignments still need IAM review.
When a complete inventory contains no hosted versions, `RA-I03` and `RA-N03`
are `SKIP`. Unavailable or incomplete inventory is not treated as an empty one.

The default assessment uses zero inference tokens. `--smoke` is a separate,
explicit exception to the read-only request policy: it selects an available
Haiku deployment, sends the fixed prompt `Reply READY.`, limits output to 16
tokens, and makes at most one inference request with no retry. It is skipped
when no suitable deployment is available. The output cap does not remove
input-token charges. The report records the smoke result and bounds without
exporting the generated response text. A smoke request proves only that this
small request completed; it does not prove class capacity or safety controls.

## What is read and which permissions are needed

The request registry fixes the service, method, path, API version and payload.
Normal operations use `GET`, with one fixed aggregate KQL query using `POST`.
The design permits read-only Resource Graph queries, but this implementation
does not issue one. Arbitrary URLs, write operations, key retrieval, and
arbitrary KQL are not accepted. Redirects are disabled; continuation links must
retain the original origin, path and API parameters, with only an allowed
pagination token added. Incomplete or rejected pagination is not a pass.

The following roles describe the permissions needed for the listed reads at
the relevant scope; the assessment never assigns them. An equivalent custom
role granting the specific read actions may be preferable. Some service roles
also grant actions this assessment never uses.

| Recorded operation | Read scope and data | Permission or role |
|---|---|---|
| `account`, `project`, `deployments` | Named account/project configuration, provisioning state, deployment model/version/SKU, identity, tags and network metadata | Azure Reader at the applicable resource scope |
| `subscription` | Target subscription state | Reader on the subscription |
| `models`, `usage` | Regional model offerings and quota allocations for the account's region | Reader on the subscription |
| `deleted_accounts` | Soft-deleted Cognitive Services account metadata visible in the subscription | Reader on the subscription |
| `roles` | Role assignments visible at the account scope | Reader with `Microsoft.Authorization/roleAssignments/read` |
| `private_endpoints`, `rai_policies` | Account private endpoint connection states and RAI policy metadata | Reader on the account |
| `policies` | Policy assignments visible at the resource-group scope | Reader with `Microsoft.Authorization/policyAssignments/read` |
| `connections` | Named project's connection metadata | Reader on the project |
| `agents`, `agent_versions` | Named project's agent inventory and version definitions, including hosted runtime identities and policy references | Foundry User on the account/project as required by the service |
| `diagnostics` | Account diagnostic categories and destination metadata | Monitoring Reader |
| `alerts` | Resource-group metric alert definitions; evaluator checks account scope, enabled state and actions | Monitoring Reader |
| `budgets` | Subscription budget amounts, filters, dates and notification metadata | Cost Management Reader |
| `defender` | Subscription Defender AI pricing-plan configuration | Security Reader |
| `search` | Optional named Search service configuration | Reader on that service |
| `index` | Optional named Search index schema and permission-filter settings | Search Service Contributor for schema read, or an equivalent custom permission |
| `vault` | Optional named vault's RBAC, network, soft-delete and purge-protection settings | Reader on that vault; no secret data-plane permission needed |
| `siem` | Connector metadata for the optional named Sentinel workspace | Microsoft Sentinel Reader |
| `spans` | A count of workspace `AppTraces` entries containing `gen_ai.` metadata during the last 24 hours | Log Analytics Reader on the supplied workspace |
| `smoke` | Only when requested: the bounded inference request | Foundry User with inference access |

The aggregate KQL query returns a count, not trace messages or payloads. It
does not establish that the matches are valid spans from this project. No
search documents, Key Vault secret values, customer business data, evaluation
jobs, model-risk files, or directory-wide identity inventory are requested.
Resource metadata can still be sensitive: agent definitions, connection
configuration, tag values and budget notification recipients may be present
in API responses held in process memory.

## Privacy, audit and sharing

The assessment sends authenticated HTTPS requests to the selected Microsoft
Azure management and service endpoints. The optional KQL query is sent to
Azure Monitor, where the workspace data already resides. With `--smoke`, the
fixed synthetic prompt is sent through the selected Foundry deployment and
is subject to that deployment's hosting and processing terms. No customer
content is sent to a model by the default assessment.

There is no assessment telemetry, third-party analytics or automatic report
upload. Credential acquisition disables Azure CLI telemetry for the credential
child process and restores the previous local environment setting afterward.
Azure can record its normal service and authentication audit events.
The returned metadata reaches the machine running the command, and the JSON
export remains at `--json-out` until its operator shares it. Sharing an export
with a facilitator or another organization is a separate action by its owner.

The export contains authored findings, aggregate counts, check/task/Zero Trust
references, and an `apiCalls` audit trail. API entries identify the operation,
HTTP method, required permission, result/status and hashed endpoint. Credential
acquisition is recorded by audience and outcome, without its token. Successful
responses, rejected requests and transport/JSON errors are distinguished.
The audit covers assessment requests; it is not a packet capture of the Azure
CLI's internal authentication exchanges.

Raw response bodies, error bodies, credentials, generated smoke text, resource
names, principal IDs, tag values and notification addresses are not copied
into the export. The assessment uses HMAC-SHA256 for exported scope and endpoint
identifiers, with a fresh random 32-byte secret generated for each run. That
secret is not exported. Identifiers can be correlated within one run but are
not stable across runs. Hashes reduce identifier exposure; they do not make a
posture report public or anonymous, because its counts and findings may still
reveal sensitive information.

Before sharing:

1. Open the JSON locally and review its scope, findings, counts and API audit
   entries against your organization's information-sharing policy.
2. Make a separate sharing copy. Remove sensitive detail from check `detail`
   fields and from the corresponding `workshopImport` task `notes` and
   `evidence` fields. Remove an entire task override if it should not be shared.
3. Keep `workshopImport.metadata.formatVersion`, pillar/task IDs, valid status
   values and the envelope structure intact if the copy will be imported.
   Keep each task's `notes` and `evidence` at or below 1,000 characters.
4. Do not attach raw Azure responses, CLI credential caches, local config,
   `.env` files, or console logs containing identifiers to the sharing copy.
   Share it using your approved channel. The command does not send it for you.

No live validation receipt is asserted by this guide. A review must link the
actual redacted export and record its date, observed results and limitations.

## Interpret results

| Result | Meaning |
|---|---|
| `PASS` | The specific observed configuration condition was met at the time of the run. This is not approval of the wider control or workshop task. |
| `WARN` | Evidence shows a gap or a condition that needs attention under the selected profile. |
| `FAIL` | An evaluated requirement was not met, including selected posture gaps under `regulated`. |
| `MANUAL` | Available evidence is insufficient, optional input is missing, access is unavailable, or a human review is inherently required. Authentication and HTTP 401/403 failures do not become passes. |
| `SKIP` | A check was not attempted, or it does not apply to the complete observed inventory: for example a dry run, no available smoke deployment, or no hosted versions for the hosted-runtime checks. Inventory reads can precede this result. |
| `ERROR` | A request, response, transport or pagination problem prevented evaluation. It is not evidence that the control is absent. |

The command returns exit code 2 for invalid configuration and 1 when a check
fails or errors, or the smoke request errors. Exit code 0 can still include
`WARN`, `MANUAL` and `SKIP`; read the findings before treating the environment
as ready.

Human review remains necessary for Marketplace eligibility and terms;
residency and processing agreements; class RPM/ITPM/OTPM capacity; group and
inherited RBAC; agent sponsors; runtime network injection and egress tests;
policy definitions, exemptions and actual enforcement; gateway bypass closure;
trace ownership; budget applicability; SIEM health; and evaluation/red-team
acceptance. Listing an assignment, connector or policy is not proof of its
effectiveness. A missing or dangling `rai_config` on an observed hosted-agent
version definition is a `FAIL`, while a valid reference still needs an enforcement
test. Claude's platform content-safety coverage gap is retained explicitly.

The `regulated` profile tightens the implemented posture checks, including
local authentication, private-only access, hosting and recovery safeguards.
It does not replace the bank's security, privacy, regulatory or model-risk
approval process. Missing evidence remains visible rather than being treated
as compliant.

## Import into the workshop board

The `workshopImport` block uses the board's version `1.0` envelope:
`metadata.formatVersion` and
`configuration.pillars.<pillar>.taskOverrides.<task-id>`. Each override carries
`status: not-reviewed`, observations in `notes`, and a `suggestedStatus` for
discussion. The import format is compatible with the workshop board's Zero
Trust-style envelope; it does not add these workshop task IDs to Microsoft's
separate Zero Trust catalog.

1. Open the workshop's **Board** page in your approved local deployment or
   dedicated domain. Select the intended workshop identifier.
2. Choose **Merge with my entries** under **Import mode**. Existing reviewed
   statuses and fields not supplied by the assessment are retained.
3. Click **Import file** and select the reviewed JSON sharing copy. Validation
   rejects unknown task/pillar IDs, invalid statuses, extra override fields,
   oversized notes, or a file larger than 5 MB before changing board state.
4. Review each suggestion and its notes with the control owner. Accept or
   reject the suggestion explicitly; a `PASS` never automatically completes a
   task. New tasks remain **Not Reviewed**, and existing task statuses remain
   as they were when merging.
5. Export the reviewed board JSON/CSV for closeout. Use the board's clear-data
   control when the workshop ends, according to your retention policy.

Readiness notes are appended during a merge and capped at 1,000 characters, so
keep the full assessment separately if you need the complete audit trail.
**Replace my entries** replaces entries in the imported pillars and can remove
existing notes, owners or statuses; use Merge for an assessment follow-up.
The board stores state in browser `localStorage`, with no automatic upload.
Sites sharing a GitHub Pages origin can share access to that storage, so use a
dedicated domain or local hosting for customer notes.

Every check links to the existing catalog `checks` fields. `ztRefs` are related
catalog references, not a claim of identical control coverage. Some
workshop-specific checks have no direct Zero Trust equivalent; their empty
reference list and `ztMapping` explanation are intentional.

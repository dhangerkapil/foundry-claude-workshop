# Notebook 39 prerequisites for Foundry Skills over MCP

**Use steps 1 to 5 for the verified demonstration.** On 18 December 2026,
the separate basic project served both reviewed credit-memo and SAR procedures
over MCP. Step 6 failed the credit draft's human-review label check before SAR
drafting. See the [run sheet](../facilitator/run-sheets/39-foundry-skills-over-mcp.md)
and the [validation report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

## Basic setup for synthetic demonstrations

1. Create a separate Foundry account and project in basic setup. This PoC
   used East US 2, S0, managed identities and Entra authentication with local
   keys disabled. Assign Foundry User on the new account to the delivery
   identity. The account and project had no customer connections or capability
   hosts. Foundry managed the package storage. No customer Blob, vault,
   Cosmos DB, Search or additional model deployment was needed.
2. Check effective policy and read back the account's access settings before
   uploading anything. Stop if the identity or network cannot reach it.
   Keep the request ID and review the approved deployment design.
3. In a fresh shell, set `FOUNDRY_PROJECT_ENDPOINT` to the project endpoint
   shown in Foundry and start the notebook kernel from that shell. The value
   overrides the project in the local config for publishing and MCP reads.
   Leave the existing Sonnet 5.5 inference locator unchanged. Close that shell
   and kernel after the demonstration.
4. Before sending a model request, follow the disposable skill check below.
   On 18 December the create, version 1 GET and matching package download
   returned HTTP 200. The GA 2.12 SDK returns a version synchronously and has
   no separate skill state field. Only the disposable skill was removed.
   Its final GET returned 404. The team then verified the MCP index and both
   procedure bodies against the reviewed text at each promoted version.

The [Skills feature support table](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/skills)
includes private networking. This publicly reachable, Entra-only PoC is for
synthetic data. For financial institutions that require customer-owned storage
or network isolation, plan standard setup with approved private endpoints
or a managed virtual network. Verify identity permissions, DNS and routing
from both the service and the delivery network. The PoC leaves the original
project's network restrictions in place.

## Original project findings

On 17 December 2026, no skill version was available for the toolbox. Linked storage blocked
the package upload (HTTP 403). The three [`fsiws-` registrations checked that day](cleanup.md#known-un-cleanable-leftovers)
returned HTTP 409 `Creating` with empty version lists. The SAR skill returned
404. This review made no Azure changes, created no skill and sent no model
requests.

## Why the upload is blocked

The [Foundry Skills API](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/skills)
must create a version in the same project as the toolbox. Both inline and ZIP
[upload probes](../probes/tools-mcp-skills.md) failed. The project identity
already holds Storage Blob Data Contributor and Storage Blob Data Owner.
The account identity holds Storage Blob Data Contributor. Neither grant
provides a network path. The storage denial identifies the blocked operation,
but leaves the exact rule and caller unconfirmed.

| Resource | What the facilitator verified on 17 December |
| --- | --- |
| Linked Blob storage | Public network access `Disabled`, zero private endpoints, `defaultAction=Allow`, `bypass=AzureServices`, no IP or VNet rules. One resource rule already covers all Cognitive Services accounts in the tenant. Anonymous blob and shared key access are disabled. |
| Linked Key Vault | Public network access `Disabled`, zero private endpoints, Azure RBAC enabled. ARM omitted `networkAcls`, so no explicit default action, bypass or VNet rules were visible. The Foundry account identity has Key Vault Secrets Officer. |
| Foundry account | Public inbound access enabled. No outbound network injection appeared on the account. The default managed network lookup returned `NotFoundError`. Inbound access alone gives the service no private route to either dependency. |

Of 22 assignments in scope, three produced Azure Policy results for these
resources, with **17 storage and 15 vault evaluations**. Two inherited
security baselines each yielded six `Audit` and one `AuditIfNotExists` per
resource. A third assignment used `Modify` for both resources' public
network settings and for storage shared key and anonymous blob access.
No `Deny` appeared in those results. [Modify can rewrite a request](https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-modify)
before it reaches the service. The custom rule conditions were unavailable.
The [separate storage experiment](../probes/skills-environment.md) requested
`Enabled` and read back `Disabled`. That result does not identify the actor
or establish that selected networks would persist.

## Why the firewall settings stayed unchanged

Foundry documents selected networks with the trusted-services exception
for a related operation, creating a dataset container. The inherited
Azure Policy `Modify` assignment governs public network access, and the storage
experiment read back `Disabled` after requesting `Enabled`. The team therefore
did not apply that configuration to shared storage. A client uploading
a package would also need its own permitted path to Blob storage.
Do not enable all networks or change the shared project's default connections.

- **Packages.** [Storage exceptions can survive disabling public access](https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security-limitations).
  Adding a narrower [resource rule](https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security-resource-instances)
  would duplicate existing coverage. [Foundry documents selected networks and trusted services](https://learn.microsoft.com/en-us/azure/foundry/how-to/configure-private-link)
  for dataset container creation. That guidance does not guarantee Skills uploads.
  Enabling public access with the current `Allow` default would expose the endpoint.
- **Connection secrets.** [Foundry uses one linked vault](https://learn.microsoft.com/en-us/azure/foundry/how-to/set-up-key-vault-connection)
  for connection secrets. The [connection removal](cleanup.md#retained-connection-awaiting-cleanup)
  failed separately with `KeyVaultErrorException` and `Forbidden`. The
  [vault trusted-services list](https://learn.microsoft.com/en-us/azure/key-vault/general/overview-vnet-service-endpoints)
  does not document a bypass for Foundry connection secrets. Verify the
  service identity and its network path separately from skill uploads.

## Delivery choices

| Choice | Cost and operational risk |
| --- | --- |
| Use the separate basic project for Public synthetic data | No new model deployment. Confirm the identity, access settings and disposable probe. Demonstrate through step 5 and discuss the failed draft. |
| Defer this lab | No new infrastructure or inference charge. Use the dated probes for discussion and leave the live demonstration out. |
| Pilot a [managed virtual network](https://learn.microsoft.com/en-us/azure/foundry/how-to/managed-virtual-network) in an isolated deployment | Use approved private endpoints for `blob` and `vault`. Budget for Private Link and any firewall required by FQDN rules. Enabling isolation is irreversible on that resource and affects agent egress across projects. |
| Deploy [Foundry with VNet injection](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/virtual-networks) | Plan a new deployment with a same-region delegated subnet of `/27` or larger, private endpoints, DNS and a connected client. Budget for endpoints, DNS, connectivity and any duplicate services. Injection requires redeployment. Incorrect DNS or routing can interrupt other workloads. |

For either pilot, two continuously provisioned endpoints alone represent
1,460 endpoint-hours per 730-hour month. Add data processing and any other
required endpoints at the [regional Private Link rates](https://azure.microsoft.com/pricing/details/private-link/).
Validate each service path before moving a shared project.

## Before a future live run

1. For customer-managed dependencies, have the network owner verify effective policy, approved endpoints and
   [private DNS resolution](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agents-networking-deep-dive)
   for Blob and Key Vault. Check creation and removal of a disposable
   connection in the pilot without displaying secrets.
2. Without invoking a model, upload one disposable synthetic skill, confirm
   `Succeeded` where a state exists, read its exact version, compare the
   downloaded instructions and remove only that test skill. Stop on
   a 403 or a persistent `Creating` and keep the request ID.
3. Confirm readable credit-memo and SAR versions in the delivery project.
   Pin both in a published toolbox and verify MCP discovery and content reads
   with the delivery identity. For isolated networks, also check the
   [toolbox network configuration](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/toolbox-network-isolation).

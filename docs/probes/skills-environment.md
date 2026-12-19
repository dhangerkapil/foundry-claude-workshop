# Additive environment check for Foundry Skills

Date: 2026-12-15. This is a bounded environment experiment for notebook 39,
separate from the notebook's end-to-end result.

The original project rejected a skill package upload with HTTP 403. Its linked
storage account had public network access disabled and no private endpoint in
the inspected configuration. An unsuccessful upload left the skill in `Creating`.
The existing account, project and storage configuration were not changed.

The authorized additive route created a separate workshop project on the same
Foundry account, one new StorageV2 account, an AAD project connection, and two
Storage Blob Data Contributor role assignments scoped only to the new storage
account. The project and storage carry `purpose=fsi-workshop`. The connection
carries the same purpose in metadata. Storage uses Standard LRS, HTTPS and TLS
1.2; anonymous blob access and shared-key access are disabled. The creation PUT
requested public network access `Enabled`; both the first resource read after
creation and the final read reported `Disabled`. No particular policy or actor
is identified as the cause of this difference.

A project capability host request specifying only the new storage connection
was rejected with HTTP 400: `Invalid connections configuration received. All
connections must be provided, else omitted.` The final GET of that exact host
returned HTTP 404, so no capability host was created.

The subsequent direct package probe used the exact notebook 39 credit-memo
revision-one instructions, SHA-256
`31364db2ff3609dbfa0035980b620d732a63a89beea7f03813b7532679c3ae82`.
The SDK reported the new AAD storage connection as `isDefault: true` and its
target as the new storage account. Package creation returned **HTTP 403**; the
probe finished at 05:25:55 UTC with the message that the configured storage
account denied the package upload. No skill version, package download
or Claude consumption succeeded. The exact service request ID is retained in
the private receipt.

Final GET-only checks confirmed both new scoped role assignments, the new
project and the new AAD connection. The new storage account contained a private
blob container last modified at 05:25:46 UTC, during the failed package probe.
This shows the service initialized a container on the new storage account; it
does not prove that a skill package was uploaded. The skill read returned
HTTP 409, `Creating`, and its version list was empty.

The bounded route remains unresolved with storage network access reported as
disabled. Upload and new-name retries stopped after this result; failed
registrations in both the original and additive projects remain in the cleanup
inventory. The original Foundry account's default project was read again and
was unchanged.

Private operation receipts remain under `.artifacts/t15/skills-environment/`.
They contain exact resource IDs, request IDs, results and removal scope. Public
evidence uses placeholders. Cleanup is an owner-reviewed removal of only the
new project, new connection, new storage account/container and its new role assignments;
no cleanup code is included in the lab. No model inference cost was incurred by
the environment provisioning and package probe; storage charges may apply.

The request shapes were checked against the official ARM references for
[project connections](https://learn.microsoft.com/azure/templates/microsoft.cognitiveservices/2025-06-01/accounts/projects/connections)
and [project capability hosts](https://learn.microsoft.com/azure/templates/microsoft.cognitiveservices/2025-06-01/accounts/projects/capabilityhosts).

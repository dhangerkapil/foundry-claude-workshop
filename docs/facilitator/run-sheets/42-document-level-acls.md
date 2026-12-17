---
lab: 42
notebook: 12-knowledge-and-iq/42-document-level-acls.ipynb
mode: demo-then-hands-on
needs:
  - Entra sign-in and Search data roles
  - D05 document ACL mapping
  - Two test identities, or an explicitly labelled synthetic push-ACL fallback
capacity:
  requests_per_run_max: 2
  rpm_per_learner: null
  itpm_per_learner: null
  cold_start: false
tasks: []
zt: []
last_verified: 2026-12-17
by: codex
---

# 42 - Need-to-know retrieval

**Accepted on 2026-12-17.** The exercise used synthetic identities. It did not test user delegation. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

Run the first code cell after each named
numbered heading. The permitted delivery mode uses synthetic push-ACL principals,
not two authenticated Entra users.

## Before (T-30 minutes)

Run `fsi-workshop preflight` and
`python -m fsi_workshop.generate_data --check`. Inspect D05's persona definitions:
the teller has `all-staff` and `branch-operations`; the credit officer has
`all-staff` and `credit-risk`. Do not mistake these logical labels for actual
Entra groups. Keep real principal mappings in ignored local configuration.

Reuse the service prepared by the
[one-time setup command](../../../12-knowledge-and-iq/README.md#provision-the-shared-services-once).
The observed `eastus2` HTTP 400 capacity error was resolved by an additive
`westus` deployment on 2026-12-15; do not change an existing resource to repeat
that route. KB retrieval requires `maxOutputDocuments >= 50`; check every
returned reference before limiting Claude's input to the first three blocks.
The separate complete-ID comparison remains the ACL oracle.

Run `python scripts/run_notebooks.py --match 42-document-level-acls --timeout 600`.
Required evidence: **1 of 1** notebook executions plus **both persona result
sets** and the deny-path check. A real two-user run must retain separate
authenticated-user evidence. If using synthetic push-ACL IDs, explicitly record
that token validation, group resolution and delegation were not tested.
The Claude guard is $0.25 with at most two
requests; the shared Search service cost is separate.

## Talk track (under 2 minutes)

"The access decision happens before generation. We compare two allowed source
sets, then verify that denied content never enters the model request. Prompting
Claude to keep a secret is not an access-control mechanism."

For a fallback, add: "These are synthetic pushed ACL claims. This demonstrates
filtering, not two people's authenticated Entra sessions." Never describe the
fallback as full end-to-end identity isolation.

## Run sheet

| # | Where to click | Exact cell / command | Behind the scenes | Point at | Say | Expected output (date, model) | If it fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | VS Code notebook, workshop kernel | First code cell under `1. Setup` | Initializes Entra client and states identity mode | Live-users or synthetic-claims label | "We name the authentication evidence before testing access." | Selected mode and configuration without principal IDs; record the date and model | Stop if the mode is ambiguous or claims come from untrusted user text. |
| 2 | Notebook data cell | Code cell under `2. Data and preparation` | Maps D05 logical ACL groups to test principals and pushes permission fields | Teller versus credit-officer group membership | "Permission metadata is separate from policy prose." | Complete mapping with no accidental public wildcard | Unknown or empty mappings must fail closed. |
| 3 | Notebook retrieval cell | Code cell under `3. Retrieve or analyze` | Queries Search separately with the two trusted claim sets | Document IDs present in one result set and absent in the other | "Compare the evidence before any model call." | Both expected allowed sets; denied IDs absent | Preserve exact query/response locally and inspect permission semantics. |
| 4 | Notebook review cell | Code cell under `4. Claude review` | Supplies the credit officer's checked evidence for one draft; the teller's separate source set was checked before generation | Model-visible source IDs and the selected persona | "The credit draft receives only that persona's allowed sources." | Cited draft using only credit-officer IDs and recorded token usage | Stop after retrieval if generation is unavailable; do not broaden permissions. |
| 5 | Notebook negative cell | Code cell under `5. Negative exercise` | Removes all claims and checks rejection before a service call, then revalidates evidence against an empty allowed set and runs the model probe | Local PermissionError and the actual model response | "Missing identity is not permission to see everything." | Fail-closed application checks and actual HTTP 400; no native end-user-token claim | Any denied document in results is a failed lab; do not continue generation. |
| 6 | Notebook evidence cell | Code cell under `6. Evidence` | Records identity mode, set comparison, deny tests and Claude usage separately | Untested identity boundaries | "A passing filter test has a defined, limited claim." | Sanitized receipt, no principal IDs, explicit limitation if simulated | Keep publication pending if identity mode or negative evidence is absent. |

## Room risks and fallback ladder

Do not switch identities in a shared browser or change a shared CLI default
subscription to make the demonstration work. Reuse the prepared test contexts.
If the two-user route is unavailable, use the documented push-ACL fallback and
state its limit. If Search is unavailable, show a genuine dated recording or
stop with a local filter-construction exercise labelled as local only. The safe
stop point is the inspected two-persona retrieval comparison before generation.

## Questions for the room

1. Why is filtering after the Claude request too late?
2. What remains untested when synthetic group IDs replace authenticated users?
3. What should happen when a caller has no valid claims?

## Evidence and known issues

**Earlier evidence.** Historical direct code-cell evidence matched the
teller's 13 and credit officer's 7 source IDs, but its draft was truncated and
is not a completed-answer pass. Test-user creation returned HTTP 403 on
2026-12-15; no user was created. The validation report records the Claude estimate. Authentication, group resolution and delegation remain untested by the
synthetic fallback. No task/Zero Trust mapping is assigned. Review the
[dated validation ledger](../../probes/knowledge-iq.md),
[compatibility matrix](../../compatibility.md),
[known issues](../../../config/known-issues.yaml) and
[responsible-AI guidance](../../governance/responsible-ai.md). Display source-set
differences in text; do not rely on colour. The
[cleanup inventory](../../delivery/cleanup.md) owns resource retirement; there
is no deletion code in this lab.

## Primary references

- [Document-level access overview](https://learn.microsoft.com/azure/search/search-document-level-access-overview)
- [Azure identity](https://learn.microsoft.com/python/api/overview/azure/identity-readme)
- [Primary-source register](../../references.md)

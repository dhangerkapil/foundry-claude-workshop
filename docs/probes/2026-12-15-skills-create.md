# Foundry Skills create on the GA path (T9 probe 7)

- **Date of evidence:** 2026-12-15 (T7 and T15 receipts, reused; not re-probed by T9)
- **Result:** fail in the validation environment, for an environment
  prerequisite rather than a Claude limitation. The historical generic HTTP 500 is
  replaced by a specific package-storage HTTP 403.
- **Evidence:** [`foundry-sdk-2-12.md`](foundry-sdk-2-12.md) (T7), and the T15
  receipts `docs/probes/tools-mcp-skills.md` and `docs/probes/skills-environment.md`
  (published with T15)

| Attempt (all `azure-ai-projects` 2.12.0, GA `.skills`) | Observed |
| --- | --- |
| T7 inline upload, `fsiws-fraud-triage-procedure` | 403: the configured storage account denied the package upload; GET then 409 `Creating`, no readable version |
| T7 multipart ZIP upload, `fsiws-fraud-triage-upload-probe` | same 403, then 409 `Creating` |
| T15 own-name inline upload, `fsiws-nb39-credit-memo` (05:08 UTC) | same 403, then 409 `Creating` |
| T15 additive project with its own new storage and AAD connection (05:25 UTC) | same 403; the new storage account reported public network access `Disabled` after creation |

Root cause as far as the receipts show: the project's linked storage account has
public network access disabled and no private endpoint; the project identity
already holds Blob Data Contributor and Owner, so a role grant cannot help. The
existing project and storage configuration were not changed, per the
additive-only rule.

**Lead disposition (Q25):** publish notebook 39 as a teaching artifact with an
explicit blocked-live limitation after the bounded additive experiment. Its
catalog state describes the artifact, not a successful Skills deployment. No
skill-backed Claude inference has run. The same storage prerequisite also blocks
cloud evaluations and red teaming on this project ([probe 9](2026-12-15-eval-targets.md),
[probe 11](2026-12-15-cloud-red-team.md)).

This says nothing about Anthropic's server-side Agent Skills API, which is a
different product and is not available on Foundry.

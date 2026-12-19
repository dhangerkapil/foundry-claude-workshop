# Tools, MCP and skills implementation plan

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

AgentBus T15 covers modules 26-28 and notebook reservations 38-40. The
authoritative requirements are the upgrade plan, research sections 5.3, 6.1-6.3
and 10, and the 20-point contract in CONTRIBUTING.md.

| Requirement | Deliverable | Acceptance evidence |
| --- | --- | --- |
| Versioned toolbox, promotion, tool search with Claude | Notebook 38 and a shared helper | Read back staged/default versions, discover and invoke MCP tools, retain a bounded Claude result and usage |
| Toolbox approval boundary | Trusted client grant in notebook 38 | An unapproved call fails before MCP execution; known issue foundry-toolbox-approval-not-enforced includes module 26. The endpoint's approval metadata is not server enforcement |
| Versioned credit and SAR skills over MCP | Notebook 39, immutable skill content and helper | Validate both packages; upload/read both versions, discover resources and invoke Claude using their instructions |
| Read-only D02 core banking with approval | Notebook 40, FastMCP-pattern server and policy tests | Real MCP round trip; trusted startup grant enforced on every request; denied account and unknown/write tool tests; audit receipt; bounded Claude result. Identity is local OS process ownership, not remote user authentication |
| Meridian, Entra ID, no deletion | All three labs | Shared dataset/config/auth helpers; no-delete gate; explicit cleanup inventory |
| Workshop delivery | Three specs, run sheets, folder README, tool-use concept doc | 20-point contract review; rendered notebook inspection; reproducible build and navigation |
| Evidence and publication | Capability rows, sanitized probe receipt, NOTICE | Date/model/tokens/cost for live runs; source path/SHA/license; explicit blocked-live disposition for notebook 39 |

Implementation uses disjoint internal assignments for the source/API audit,
skills lab and banking lab. T15 owns toolbox 38, shared integration, live checks,
catalog publication and the consolidated review.

The reference project's prior SDK probe found that skill package storage rejects
both supported upload routes with HTTP 403. It also established working toolbox
versioning and tool discovery. T15 will recheck its own path, retain actionable
errors, and label any incomplete live path explicitly. Existing storage networking and
project configuration will not be changed: the approved plan permits additive
workshop resources only. Any remaining environmental prerequisite will carry
the exact evidence and independent review rather than a successful-live claim.

The route audit for notebook 39 will record the following, including rejected
routes and the rule or API contract that makes them inapplicable:

| Candidate route | Evidence to record |
| --- | --- |
| GA inline upload using the mapped identity | Own skill name, date, exact service status; successful version GET or retained failed registration |
| GA multipart ZIP upload | T7's independent same-project receipt, plus a new attempt only if request shape or prerequisites changed |
| Additive storage account / connection | Whether the Skills API accepts an alternate target; if it always uses project storage, changing that existing project's configuration conflicts with the additive-only rule |
| Additive storage RBAC assignment | Existing project/account identity role evidence. Do not add duplicate grants when Blob Data Contributor/Owner already exists; record why they cannot repair a network denial |
| Private networking route | Existing endpoint and network evidence; adding connectivity is considered only if supported without changing any existing resource and independently reviewed |
| Anthropic-hosted Skills API | Different API/hosting product, not a substitute for versioned Foundry project Skills over MCP; no API-key or unapproved-hosting switch |
| Additive project | Q25 authorized one separate workshop project, storage and connection attempt. The same package-upload 403 ended that bounded route; it did not satisfy live acceptance |

Q23 independently confirmed the original storage constraint. Q25 authorized the
bounded additive experiment and publication of notebook 39 with a blocked-live
note if the same denial persisted. That denial occurred. Publication now means
the teaching artifact is built; it does not mean Skills loading or skill-backed
Claude inference succeeded. The environmental prerequisite remains explicit in
the [environment receipt](skills-environment.md).

The lead's 2026-12-15 update to the team plan moves missing live runs to T24's
sequential validation pass. Notebook 38 can therefore be built with **live run
pending (T24)** while retaining its partial diagnostic evidence. Notebook 40's
existing live receipt and notebook 39's Q25 limitation remain unchanged. Final
T15 acceptance requires publication, all applicable gates and review; release
still requires T24's live validation. This replaces the earlier publication hold
on notebook 38, without changing its live acceptance criteria in the table above.

Both MCP clients use the shared get_credential chain and the FoundryToolbox
refreshing bearer transport for the https://ai.azure.com/.default audience.
Claude uses the shared key-rejecting build_async_client helper. Skill/resource
text is untrusted context: it cannot override the system role, add executable
tools, enable scripts or change the trusted host's approval grant. Test these
structural boundaries independently from whether a model follows a prompt.

Validation proceeds from targeted helper tests to notebook execution, followed
by the required unit/contract, Ruff, renderer, notebook lint/build, no-delete and
link gates. Long checks run as AgentBus jobs. Public files contain placeholders;
raw cloud receipts and executed notebook outputs remain in ignored .artifacts.

The notebook 38 transport selects the supported MCP client's explicit legacy wire mode
for the reference endpoint. FoundryToolbox retains authenticated HTTP transport;
Agent Framework receives a caller-owned client. Regression checks cover
preauthentication order, the two-tool discovery allowlist and cleanup on startup
failure, body failure and cancellation. This protocol correction does not replace
the required live interpreter receipt or final publication gates.

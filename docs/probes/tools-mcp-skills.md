# Tools, MCP and skills validation

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Date: 2026-12-15 UTC. AgentBus T15. See the
[acceptance plan](tools-mcp-skills-plan.md) and
[SDK prerequisite evidence](foundry-sdk-2-12.md).

This receipt distinguishes local tests, actual cloud execution and outstanding
acceptance. Raw identifiers, service errors and executed outputs remain only in
the ignored `.artifacts/t15/` and `.artifacts/executed/` directories. Public
evidence uses `<your-foundry-resource>` and `<project>` placeholders.

| Notebook | Local implementation | Live acceptance |
| --- | --- | --- |
| 38 Toolbox for Claude | Built: version staging/promotion; trusted client grant; tool search; bounded synthetic arithmetic | Direct legacy MCP discovery/search and expected interpreter output observed; complete SDK live run pending (T24) |
| 39 Skills over MCP | Credit-memo and SAR procedures; immutable version references; read-only instruction loading | Blocked: own-name GA upload 403 and readback 409 Creating on 2026-12-15; no skill-backed inference |
| 40 Read-only banking MCP | D02 projection; host startup grant enforced for every call; hash-linked audit records; real stdio round trip | Passed execution and control checks, 2026-12-15; draft factual error retained for human review |

No row marked pending is a successful end-to-end run. Lead decision Q25 permits
publishing notebook 39 with its explicit blocked-live limitation after the bounded
additive experiment. Its catalog build state describes the teaching artifact,
not a successful Skills deployment. The lead's 2026-12-15 team-plan update permits
notebook 38 publication with **live run pending (T24)**. Its partial receipts do
not meet the complete notebook's live criteria. Release remains gated on T24.

## Boundaries verified by implementation

Foundry toolbox approval metadata is advisory to the consumer. The notebook 38
client checks its trusted host grant before dispatch; it does not claim that
Foundry refuses unapproved MCP calls. Its fixed arithmetic wrapper exposes no
banking write operation or unrestricted model-generated code.

Notebook 40 uses MCP 2.2's `MCPServer`, the renamed FastMCP surface. A trusted host
fixture supplies the startup grant. Each raw MCP call is checked before parameter
coercion and dispatch, including unknown tools. Identity is local OS process
ownership; there is no remote user identity or real human-approval transaction in
this PoC. The audit hash chain detects local accidental changes when independently
anchored; it does not defeat an attacker who can rewrite both the log and anchor.

Notebook 39 treats skill text and case evidence as lower-priority untrusted
context. It does not grant scripts, additional remote tools or new approval
privileges from text. Successful loading of both pinned versions is required;
an upload or read failure cannot silently become model recall or a substituted
skill.

## Skill prerequisite route audit

T7 exercised GA inline and multipart ZIP upload in the same mapped project on
2026-12-15 UTC. Both returned package-storage HTTP 403 and left registrations
whose GET returned 409 Creating with no readable versions. Its read-only ARM
receipt found disabled public networking, no private endpoint connection and
existing Blob Data Contributor/Owner roles. Q23 requests independent verification
of supported additive-only alternatives for T15.

Independent review in Q23 confirmed the same-project constraint on 2026-12-15.

| Route | Concrete disposition |
| --- | --- |
| GA inline and ZIP upload | Both T7 receipts report the configured storage account denied the package upload; T15's own-name attempt is recorded separately below when complete |
| New storage account or connection | The Skills API exposes no alternate storage-connection/container argument. Packages use the project's configured connection; redirecting it changes an existing project |
| Add a role assignment | Existing project identity has Blob Data Contributor and Owner. A duplicate grant cannot repair disabled network access |
| New private endpoint | The Foundry account has no network injection. A private endpoint alone would not carry backend upload traffic; adding the required connection and injection changes existing resources |
| Existing AzureServices/resource-instance exceptions | Public network access is Disabled. These exceptions do not permit this traffic until the existing account is changed to selected-network public access |
| Anthropic-hosted Skills API | Different product/API and hosting path; cannot satisfy Foundry project Skills over MCP acceptance |
| New project | Q25 authorized an additive workshop project, new storage, connection and scoped grants. The exact same credit package returned 403; no skill consumption succeeded |

No existing storage or project configuration was changed. The lead-approved new
project experiment is documented in the [environment receipt](skills-environment.md).
The storage PUT requested public networking enabled, but the final read-only GET
reported Disabled. Its AAD connection was returned as default; a new private
container was present with a modification time during the package attempt. The
service still denied upload at 05:25:55 UTC. The responsible configuration change
and complete missing prerequisite remain unresolved; no particular tenant policy
is inferred from this evidence alone.
No further provisioning or new-name retries followed. This does not establish
that Foundry Skills are generally unsupported.

T15's own bounded GA upload ran at **05:08:39-05:09:03 UTC on 2026-12-15**.
`fsiws-nb39-credit-memo` returned `SkillProvisioningError` wrapping HTTP 403:
"the configured storage account denied the package upload". GET then returned
HTTP 409: "Skill 'fsiws-nb39-credit-memo' is in state 'Creating' and cannot be
retrieved." The helper stopped before the SAR skill or skills toolbox was
created. No inference ran in this upload probe. Raw request IDs remain in
`.artifacts/t15/skill-upload.json` (AgentBus J226). Its successful job exit means
the expected failure receipt was captured, not that the skill was deployed.

## Notebook 40 live receipt

The complete notebook passed on 2026-12-15 at 05:34:44 UTC (AgentBus J245,
290.16 seconds). MCP returned exactly two read tools, one authorized account and
three of 29 postings. Unauthorized account, unknown write tool, injected approval
and over-limit calls were denied. The MCP audit had seven records; the separate
local negative-test audit had three. Claude Haiku 5.5, Hosted on Azure, returned
an `end_turn` draft; the unsupported `temperature` request returned the expected
HTTP 400. No code-cell errors remained.

The draft called a USD 90,454.62 debit the largest movement despite a
USD 102,551.89 credit in the supplied evidence. This is a documented factual
error for the investigator to correct. Execution success verifies the control
and transport path, not the accuracy of every model statement.

## Notebook 38 remaining check

The 05:30:58-05:38:16 UTC attempt (J246) read back baseline version 1 and
candidate/default version 2, preserved the default while staging, and completed
the explicit promotion. Positive and deliberately unmatched MCP search reached
Claude Sonnet 5.5. The model called the fixed calculator, but the returned
interpreter text did not contain the independently expected total of 320,741
cents, so the helper failed rather than accepting a model narrative. The full
notebook did not pass. A bounded direct response diagnostic is retained privately.

A later direct MCP diagnostic on 2026-12-15 failed before discovery with
`ListToolsResult` validation errors for missing `cacheScope`, `resultType`
and `ttlMs`. The installed MCP 2.3 client defaults to the modern wire schema;
the endpoint returned a legacy list envelope. The helper now composes
FoundryToolbox's authenticated transport with the SDK's explicit
`Client(mode="legacy")` and Agent Framework's caller-owned client wrapper.
Response validation and the trusted host approval boundary remain enabled.
This correction still requires a complete live rerun; it is not a passing receipt.

A six-minute raw-protocol diagnostic (AgentBus J310, 08:23:08-08:29:22 UTC)
timed out during Azure CLI token acquisition before any MCP request. Its stage
receipt and thread trace show no interpreter call or model inference. This is
an inconclusive host/authentication attempt, not evidence of a sandbox platform
limit or a successful legacy-protocol run.

The follow-up on 2026-12-15 (J345/J348) identified a diagnostic command error:
`az account get-access-token` rejects simultaneous `--tenant` and
`--subscription` selectors. It stopped before any MCP, interpreter or model
request. The corrected diagnostic selects the mapped subscription and requires the
returned tenant and subscription to match; its completed outcome follows. This error is not evidence that a new sign-in is required or that the
toolbox capability is unavailable.

On **2026-12-15 at 13:11:52 UTC**, J388 completed the corrected direct diagnostic.
CLI authentication passed after 246.03 seconds including the unsuccessful cache
selection. The endpoint negotiated MCP **2025-11-25**; discovery and positive
search passed. One fixed calculation returned HTTP 200 with `isError: false`
and service execution output containing **MERIDIAN_NET_MOVEMENT_CENTS=10968202**.
The text was wrapped as an `execution_output` representation with an escaped
newline. The diagnostic expected a standalone marker line, so its strict matcher
reported failure despite the expected value being present in the service output.
The original failed receipt is unchanged; a separate local reconciliation binds
its hash and checks the exact wrapped output against the independent signed sum.

This establishes the direct legacy MCP/interpreter response, not a complete
Agent Framework notebook run. No Claude request, toolbox promotion or management
provisioning occurred. One interpreter operation was dispatched and a container
identifier returned; its session charge is unmeasured. Notebook 38 is built with
the full SDK live run pending (T24). Do not repeat
the diagnostic just to change its status.

The earlier 320,741-cent result expectation used an unsigned mixed-account
snapshot and is superseded. The current helper selects one account's first five
posted USD transactions and preserves credit/debit signs. Its independent
expected net movement is 10,968,202 cents, not a closing balance.

An earlier attempt returned HTTP 400 for Sonnet's `thinking: disabled`; the
service prescribed `between_tools`, which this helper now sends. Haiku's
successful notebook 40 run accepted `disabled`. These are model-specific results.

## Tests and cost

The new legacy-client lifecycle cases passed on **2026-12-15 at 10:43:40 UTC**
(AgentBus J332): **6 passed, 26 deselected**, followed by a clean scoped Ruff
check; the complete job took 199 seconds. These mocked cases verify
preauthentication, the discovery allowlist and resource cleanup on startup
failure, body failure and cancellation. They do not establish live protocol
compatibility.

The complete focused helper suite then passed on **2026-12-15 at 11:07:32 UTC**
(AgentBus J346): **60 passed in 26.92 seconds**, with 99 seconds for the whole
job. This used Python 3.13.18 on Linux with the committed dependency lock,
including MCP 2.3.0, Agent Framework 1.27.0 and Projects 2.12.0. It covers the
toolbox, skills and banking helpers, including real local MCP stdio requests.
The preceding direct WSL launch failed before tests started; the PowerShell
launch route completed. The final isolated repository gates are recorded with
the T15 publication review; this earlier focused run does not replace them.

The existing practical-documentation contract passed on **2026-12-15 at
12:28:03 UTC** (AgentBus J368, **1 passed**) after restoring the prerequisite
and cost heading in the tool-use concept doc. This was a targeted contract
check, not the final repository suite.

Unexecuted source previews for notebooks 38-40 were generated with nbconvert
and the locally bundled Mermaid 12.4.1 renderer (J380, 12:53:08 UTC). The title,
readiness and architecture views were inspected at **1440 x 1000**: all three
diagrams rendered without syntax errors or clipped labels, and no horizontal
overflow was observed. The previews clearly retain 38 pending, 39 blocked live
and 40 historical execution evidence. This visual check does not execute cells
or satisfy notebook 38 live acceptance. Private screenshots and source hashes
are retained under `.artifacts/t15/visual-r8/`.

Before the legacy-client change, focused helper checks: **54 passed** (AgentBus J281), including refreshable
MCP credentials, version/ownership controls, skill read boundaries, actual MCP
stdio requests and denied escalation. An earlier repository-wide unit/contract
snapshot passed **752 tests** (J222). The final T15 publication review records
its exact candidate, repository gates and scoped commit separately.

J253 passed Ruff, all three renderer checks, notebook build and lint, and 598
relative-link checks. The additional no-delete check saw an unterminated string
at `tests/unit/test_claude_stack.py:255` while its owner was editing that file.
This is not an all-green final snapshot. The final unit/contract job is tracked
separately; no incomplete job is recorded as passing.

Notebook 40's successful run returned **565 input / 326 output tokens**, no cache
tokens, and a **USD 0.000219** estimate from the configured role prices. Its
previous positive attempt returned 565 / 308 tokens, USD 0.000210, before the old
SDK keyword failed the negative cell. These are model estimates, not Azure
invoices. They do not include every failed attempt or provisioning/storage cost.
Notebook 38's interpreter session charges must be reported separately from model
tokens. Rejected requests may not return usage; missing usage does not establish
zero billing. Notebook 39 never reached skill-backed inference.

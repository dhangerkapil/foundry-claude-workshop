# Foundry Agent Service SDK 2.12 verification

Date: 2026-12-15 UTC (2026-12-14 in the facilitator's local session).
Task: T7; [acceptance plan](foundry-2-12-plan.md).

## SDK contracts and offline checks

The installed `azure-ai-projects` version is **2.12.0**. The implementation was
written independently after inspecting that wheel and the approved Azure SDK
samples at `e5345c9da5382ac718401360bd48bda350e3e3c3`. No sample code or teardown
was copied. See the sample paths in the acceptance plan.

| Surface | Observed contract and implemented behavior |
| --- | --- |
| Skills | GA `client.skills.create(..., inline_content=..., default=True)` returns `SkillVersion` synchronously. Neither it nor `SkillDetails` exposes the preview `state` field. Creation verifies the returned version is readable. Reuse compares the downloaded SKILL.md instructions and description. |
| Toolbox | Create or reuse a content-matched immutable version; explicitly promote it with `toolboxes.update(default_version=...)`. `make_default=False` leaves the default untouched. |
| Prompt agents | Create or reuse a version; configure its Responses endpoint with a fixed 100% version selector; invoke through `get_openai_client(agent_name=...).responses.create(input=...)`. |
| Nested tool errors | A completed outer response can contain a failed MCP invocation or discovery result. The flattened result preserves that failure and fails the smoke check. |
| Hosted agents | Deterministic named ZIP, `HostedAgentDefinition`, `CodeConfiguration(runtime="python_3_13", dependency_resolution="remote_build")`, and `ProtocolVersionRecord(protocol="responses", version="2.0.0")`. Changed source or definition creates a version; unchanged content reuses one. The deployment script waits for readiness before pinning traffic. |
| Preview opt-in | GA is the default. Optional `rai_config` and hosted `egress_policy` enable preview on an owned client; callers supplying a client must opt in explicitly. The installed `get_openai_client` implementation accepts an agent name without preview opt-in, despite its stale docstring. |
| Credentials and scope | New names use `fsiws-` and `purpose=fsi-workshop` metadata; skill requests carry metadata in SKILL.md. Stored MCP tools require an explicitly configured Entra-authenticated project connection. Stored bearer tokens are rejected and request-time tool overrides are unsupported. No deletion implementation was added. |

The final corrected batch passed **588 unit and contract tests** in 236.27 seconds
(AgentBus J169). Cases cover connection metadata without secret retrieval,
preflight before writes, input/conversation-only invocation, 403/409 diagnostics,
version reuse, endpoint promotion and nested MCP errors. The no-delete contract
passes. The earlier implementation milestone passed 568 tests.

Ruff and all generated matrix/concept/README checks passed, as did notebook
reproducibility and notebook-cell lint for 36 notebooks. The link check found
**521 relative links across 129 Markdown files, with no broken links** (J170).
These checks are local; the unit tests make no network calls.

## Live results

The first read-only check against the endpoint named in the task returned
`ResourceNotFound: The project does not exist`. ARM also returned
`ResourceGroupNotFound` for the resource-group name in the brief. A lookup of the
exact named account in the mapped subscription found it under a different group,
with a transposed default-project name. The subscription, tenant and signed-in
account match the repository map. Read-only inventory using the ARM-reported
default-project endpoint succeeds. AgentBus Q20 independently confirms that the
brief transposed the names and the corrected route is the intended same-account
default project. The lead also approved that correction in Q21. It is recorded
in the decision log. The probes used the existing repository authorization.

Raw endpoint, identity and resource receipts remain only in the ignored
`.artifacts/t7/` directory. Public evidence uses placeholders. No environment
identifiers or credentials belong in this file.

| Check | Observed result |
| --- | --- |
| Prompt create, endpoint pin and repeat | Agent version **1** created; repeated provisioning reused **1**. |
| Positive agent-bound invocation | `claude-sonnet-5-5`, **completed**, **49 input / 66 output tokens**; one concise synthetic fraud explanation. No Opus call or load test. |
| Toolbox create, promotion and repeat | Tool-backed workshop toolbox version **1**, default **1**; repeated provisioning reused **1**. `purpose=fsi-workshop` metadata read back. |
| Inline GA skill creation | **403 forbidden**: configured storage denied the package upload. This replaces the historical generic 500 with a specific prerequisite error. Subsequent GET returns **409 Creating** and version listing is empty. |
| Alternate GA multipart ZIP skill upload | Also **403 forbidden** with the same storage-package-upload message; subsequent GET returns **409 Creating** and version listing is empty. |
| Skill-only toolbox after failed skill upload | **400 invalid_payload** because neither a tool nor a usable skill remained. The independent tool-backed toolbox succeeded; no substituted skill is claimed. |
| Zero-match MCP discovery | `tools/list` advertised `tool_search`; `tools/call` with a deliberately unmatched query returned **HTTP 200**, `result.isError=true`, and “No tools matched query ... Try a broader query.” This is a semantic tool error, not an empty successful match list. |
| Agent-bound request-time overrides | A combined negative request was rejected **400 “Not allowed when agent is specified.”** A separate request containing only `input` and `tools` reproduced the same 400. The request-time tools path was removed from helpers, scripts and examples. No conclusion about a configured agent's handling of zero-match results is inferred from these rejected requests. |

The only successful inference consumed 115 tokens. Azure billing cost was not
queried; token counts are the measured usage. Rejected negative requests supplied
no usage. Automatic inference retries were disabled, with no 429 observed. Each
probe records an operation before sending it and refuses to overwrite its receipt.

The direct MCP result is recorded separately from an agent response. `_flatten`
detects response-level errors and MCP output-item `error` / `status="failed"`.
It does not reinterpret an arbitrary serialized tool-output string as MCP JSON.
The direct result alone does not establish whether a configured agent recovers
from, or aborts after, a zero-match search.

### Skill storage prerequisite

Read-only inspection of the current project's configured storage connection and
ARM resource found **public network access disabled** and **no private endpoint
connections**. The project managed identity already has Storage Blob Data
Contributor and Storage Blob Data Owner; the account identity has Blob Data
Contributor. Adding another role assignment would not address the observed
configuration. Both supported upload routes fail at the package-storage step.

No storage networking, identity roles, project connections or existing resources
were changed. The approved plan allows additive workshop artifacts and forbids
modifying existing resources. Q22 tracks independent verification of this
environment prerequisite. Successful skill readiness is **not claimed**.
`create_skill` now raises `SkillProvisioningError` with the skill name and storage
prerequisites for 403 upload failure or a 409 Creating conflict. The provisioning
script stops clearly; it neither substitutes an unrelated skill nor deletes a
stuck registration.

### Resource receipt for cleanup

| Resource | Observed state | Purpose / metadata |
| --- | --- | --- |
| `fsiws-fraud-triage-procedure` | Failed inline upload; GET 409 Creating; no readable versions | Synthetic fraud skill; purpose metadata supplied in inline content, package persistence failed |
| `fsiws-fraud-triage-upload-probe` | Failed multipart upload; GET 409 Creating; no readable versions | Alternate upload probe; purpose metadata supplied in SKILL.md, package persistence failed |
| `fsiws-claude-toolbox` | Version 1, default 1, repeated version 1 | Synthetic calculation tool; `purpose=fsi-workshop` |
| `fsiws-t7-sdk-probe` | Version 1, endpoint pinned to 1, repeated version 1 | Bounded Sonnet prompt probe; `purpose=fsi-workshop` |
| `fsiws-t7-tool-search` | Version 1, default 1 | Isolated tool-discovery probe; `purpose=fsi-workshop` |

Keep both failed skill registrations in the cleanup inventory. Their failed
uploads are not successful deployed skills, but they still reserve names.
Resource locations use `<your-foundry-resource>` / `<project>` placeholders in
the shared cleanup file; raw ARM IDs and request IDs stay in ignored receipts.

Hosted containers, RAI enforcement and egress enforcement are **not live-tested**
by T7. The optional policy payload tests establish wiring only. An empty egress
credential-rule list retains existing behavior; it does not deny all network
traffic. A policy attachment is not evidence that Claude content filtering or
application approval is enforced.

## Integration notes

The downstream notebook refresh must replace the legacy `fsi-` names in notebook
35 and bind the toolbox with an existing Entra-authenticated project connection
inside the stored agent definition. Neither stored bearer tokens nor request-time
tool overrides are supported by the helpers. This supersedes the earlier
invocation-time authorization suggestion, which the live probe disproved.
The provisioning preflight checks connection existence and Entra credential
metadata without fetching secrets. It does not establish toolbox reachability
or runtime identity permissions; a connection-backed agent invocation remains
untested by this probe.
Notebook sources are outside T7's assigned scope. The compatibility-matrix and
cleanup-inventory task consumes this receipt; T7 does not edit those shared files.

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
| Credentials and scope | New names use `fsiws-` and `purpose=fsi-workshop` metadata; skills carry metadata in SKILL.md. Stored MCP tools use an explicitly configured Entra-authenticated project connection. Transient bearer authorization belongs only in invocation arguments. No deletion implementation was added. |

The final full gate passed **568 unit and contract tests** in 167.26 seconds,
including 49 focused Foundry helper/script cases. The earlier focused run passed
45 tests; four nested MCP-result cases were then added. A first full run caught
a temporary-file cleanup call in a new test; the corrected test creates an
incomplete fixture directly and satisfies the repository's no-delete contract.

All lint, generated matrix/concept/README checks, notebook reproducibility,
notebook-cell lint and relative-link checks passed in the initial implementation
batch. The checks are local and do not make network calls from the unit tests.

## Live probe state

The first read-only check against the endpoint named in the task returned
`ResourceNotFound: The project does not exist`. ARM also returned
`ResourceGroupNotFound` for the resource-group name in the brief. A lookup of the
exact named account in the mapped subscription found it under a different group,
with a transposed default-project name. The subscription, tenant and signed-in
account match the repository map. Read-only inventory using the ARM-reported
default-project endpoint succeeds. AgentBus Q20 independently confirms that the
brief transposed the names and the corrected route is the intended same-account
default project. The correction is recorded in the decision log; Q21 also notifies
the lead. The bounded probe runs under the existing repository authorization.

Raw endpoint, identity and resource receipts remain only in the ignored
`.artifacts/t7/` directory. Public evidence uses placeholders. No environment
identifiers or credentials belong in this file.

The prepared bounded probe creates/reuses a skill, toolbox and Sonnet 5.5 prompt
agent, makes one short prompt call, and probes zero-match toolbox search over
MCP. It records each operation before sending it and refuses to overwrite an
existing receipt, so a resumed session can inspect what already happened.
The SDK inference client disables automatic retries and the probe stops on 429.

| Planned resource | Purpose | Created by this run |
| --- | --- | --- |
| `fsiws-fraud-triage-procedure` | Synthetic fraud skill | Not yet |
| `fsiws-claude-toolbox` | Skill-backed workshop toolbox | Not yet |
| `fsiws-t7-sdk-probe` | One bounded Sonnet 5.5 prompt invocation | Not yet |
| `fsiws-t7-tool-search` | Isolated zero-match tool-discovery probe | Not yet |

Hosted containers, RAI enforcement and egress enforcement are **not live-tested**
by T7. The optional policy payload tests establish wiring only. An empty egress
credential-rule list retains existing behavior; it does not deny all network
traffic. A policy attachment is not evidence that Claude content filtering or
application approval is enforced.

## Integration notes

The downstream notebook refresh must replace the legacy `fsi-` names in notebook
35 and pass transient toolbox tools to `run_agent`, rather than storing their
bearer token in `create_prompt_agent`. Notebook sources are outside T7's assigned
scope. The compatibility-matrix and cleanup-inventory task consumes this probe
receipt; T7 does not edit those shared files.

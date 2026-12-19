# Hosted Claude security source audit

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Source/API audit date: 2026-12-15. **Live run pending (T24)** for notebook 49.
The implementation and unit tests are not evidence that a particular Foundry
project accepted an egress policy or enforced it at runtime.

## Sources and permitted adaptations

| Source | Pinned revision and paths | Use |
| --- | --- | --- |
| `microsoft-foundry/foundry-samples` (MIT) | `ccdca55ace2625801e60eb3ecc9f699895aa6f19`, `samples/python/hosted-agents/agent-framework/responses/25-claude-foundry-toolbox/azure.yaml` | Python 3.13 hosted service, azd manifest, Responses 2.0.0 and toolbox endpoint pattern |
| `microsoft/ignite26-BRK240` (MIT code) | `6e62b97599969a24d566557f6ffac467250e6076`, `src/deal-economics/azure.yaml`, `infra/guardrail.json` | Existing-project endpoint, `rai_policy` manifest attachment and FQDN egress payload shape |
| `Azure/azure-sdk-for-python` (MIT) | `e5345c9da5382ac718401360bd48bda350e3e3c3`, `sdk/ai/azure-ai-projects/samples/hosted_agents/rbac_util.py` | Account-scope Foundry User requirement for the hosted identity |

The local BRK240 clone's code license is MIT and its separate documentation
license is CC BY-SA 4.0. Its prose was not copied. The policy gate and tests are
original workshop code. The financial examples use the workshop's Public,
synthetic D07 fixtures. NOTICE records these paths and revisions. The sample25 file and the BRK240 manifest/RAI JSON were inspected;
no claim is made that a differently named egress sample was executed.

## Boundaries that the implementation enforces

- A new `fsiws-` agent receives the policy. The shared account's existing
  policies and agents are only read for before/after comparison.
- Audit and Enforced use separate new policies and separate new diagnostic
  agent variants. A dangling reference belongs to a third new agent only.
- The hosted runtime uses an explicit Foundry base URL and a refreshing Entra
  managed-identity credential. Static keys and tokens are rejected.
- The toolbox endpoint must belong to the configured project and include an
  immutable numeric version. Discovery alone is not a successful toolbox test.
  A fixed host-owned arithmetic operation calls `tools/call`; the observed
  output must equal the independently computed D07 amount in cents.
- No model input becomes code or an approval. The only business-write example
  records an in-memory synthetic receipt, capped at USD 10,000. Distinct eligible
  maker/checker fixture identities come from the staged directory. Only these
  two minimized directory rows are packaged; no directory fields are sent to
  Claude. No money moves and no authenticated human approval is claimed.
- Every Claude invocation uses the shared `BudgetGuard` with one request,
  a USD 0.125 limit, a 12,000-byte input limit and 800 output tokens. The notebook
  also shares its USD 0.50/four-request guard. Staged prices must name the same
  deployment as `ANTHROPIC_MODEL`; `FSIWS_RUNTIME_CONFIG` exposes this contract
  without a model or toolbox call. Compute and interpreter meters are separate.

## Required T24 live receipts before release

The public runner is `scripts/provision_hosted_lab.py`. Its default output is
`.artifacts/nb49/hosted-live.json`; task validation can select `.artifacts/t18/`
using `--output-dir`. Raw CLI logs and Azure identifiers remain gitignored.
A rerun reads its journal and refuses to overwrite an unowned agent
or a role assignment with different properties. The runner starts as an AgentBus
job, never as a session-owned long command.

Acceptance requires all of: azd deployment success, immutable version and RAI
attachment readback, account-scope Foundry User readback for the new identity,
a successful hosted `tools/call`, the live policy denials and idempotent receipt,
a reachable Audit disallowed destination that fails with Enforced, an allowed
destination that still succeeds, the dangling-reference observation and local
readiness denial, and the existing notebook36 agent's before/after response.
A generic 500 is not evidence of egress denial. Transport failures are preserved
and compared with the paired Audit result. Policy attachment does not prove
Claude deployment-time filtering or compliance.

The documented `rai_config` fail-open risk is a hypothesis to test. If the
service rejects a dangling reference, record that actual safer behavior; do not
manufacture a fail-open pass. Missing privileges, quota, feature availability
or evidence leave the live path unverified. Source publication does not waive
the T24 release gate.

## Primary documentation

- [Hosted agents](https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents)
- [Deploy your own code](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-deploy-own-code)
- [Hosted-agent guardrails](https://learn.microsoft.com/azure/foundry/agents/how-to/add-hosted-agent-guardrails)
- [Toolboxes](https://learn.microsoft.com/azure/foundry/agents/concepts/toolbox-overview)

Known issue `foundry-toolbox-approval-not-enforced` applies: toolbox approval
metadata is not the hosted application's authorization gate.

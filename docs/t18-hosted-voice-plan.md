# T18: hosted and voice agents implementation plan

> **Historical record.** This page describes work before the final validation sweep.
> See the [17 December 2026 report](../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts) for the outcome of each notebook.

Status: source publication in progress; live run pending (T24). No end-to-end live pass claimed.

The source of scope is the approved upgrade plan, research sections 4.3, 5.6,
6 and 10, and the catalog's reserved notebooks 49-52. New Azure resources are
additive and prefixed `fsiws-`. Raw receipts stay in `.artifacts/t18/`.

| Acceptance criterion | Deliverable | Evidence required |
| --- | --- | --- |
| Hosted Claude deployed with azd, toolbox and agent identity | Notebook 49, isolated hardened runtime | Deployment receipt, toolbox version and trace of a successful hosted tools/call through its versioned MCP endpoint |
| Egress Audit then Enforced; valid guardrail attach and dangling-reference negative test | Notebook 49 helper and provisioned controls | Policy readback, denied egress and fail-open observation distinguished from application fail-closed behavior |
| Only write path, USD 10,000 maximum and independent maker/checker | Hosted application policy gate | Adversarial unit tests and live rejection receipt |
| Account-scope Foundry User for the hosted identity | Additive deployment configuration | Account-scope assignment readback; no existing role changes |
| 08:00 payment-exception sweep over D07 with human approval | Notebook 50 and routine helper | Trigger configuration, live dispatch and retained draft/approval evidence |
| Durable D03 case recovery and Foundry memory | Notebook 51 | Restart/replay tests, GPT chat and embedding memory receipts, Claude review |
| D06 card-lost voice hotline with step-up authentication | Notebook 52 | Cascaded voice session, playable audio and transcript, denied unauthenticated action |
| Every notebook meets all 20 contract items | Specs, generated notebooks, four run sheets | Contract tests and human review |
| Catalog and documentation match actual support | Built source entries with explicit T24 live deferral; folder README, concept doc, compatibility, NOTICE and cleanup inventory | Source pins, dates, exact outcomes and sanitized costs |
| Repository gates and independent review | Scoped commit after checks | Test/lint/render/link outputs, Claude review |

Parallel scopes: T37 owns hosted helper/runtime/tests; T38 owns notebook 51,
memory helper/tests and its run sheet; T39 owns notebook 52, voice helper/tests
and its run sheet. T18 owns notebook 49, notebook 50/routines, integration,
live jobs and shared-file edits. Delegates do not commit or edit shared files.

Execution order: verify SDK/sample interfaces and source licensing; implement
bounded helpers and failure tests; run additive live probes through AgentBus
jobs; integrate supported paths and receipts; generate notebooks/tables;
run required repository gates; request final review. If a prerequisite fails,
record the exact error and try the remaining authorized routes. An offline
simulation or source audit is never labeled a successful service execution.

Each significant step is checkpointed on AgentBus. Shared files are reread
immediately before editing. No push, no deletion code, and no environment
identifiers or raw notebook outputs are committed.

## Review clarifications and execution boundaries

- Egress uses new `fsiws-` ARM RAI policies attached only to new notebook 49
  versions/agents, with separate Audit and Enforced resources. Before changes,
  read existing policy state; afterwards compare it unchanged. Never attach a
  policy to the whole shared account/project. If version-specific attachment is
  unavailable, stop that path and record the limitation. Record the resource
  IDs and undo in AgentBus: detach only the newly attached version's policy or
  retire the new lab agent through the cleanup owner, without changing existing
  agents. Regression-probe notebook 36's existing Messages agent after enforcement.
- Runtime code lives only in `src/hosted_agents/fsi-hardened-agent/`. Notebook
  36's existing runtime directories are outside this task's edit scope.
- Notebook 49 must show toolbox invocation evidence, not just discovery. The
  run sheet names `foundry-toolbox-approval-not-enforced`; the runtime supplies
  its own authorization gate independently of toolbox approval metadata.
- Every application write requires host-held maker/checker context, distinct
  people and a USD 10,000 maximum. Model-supplied maker/checker names never grant
  authority. Tests include self-approval and forged approvers.
- Notebook 50 means **08:00 UTC** (`0 8 * * *`, zone `UTC`). A content-addressed
  routine starts disabled, is enabled only around one bounded manual dispatch,
  and is disabled in `finally` with readback. A completed manual dispatch is not
  reported as a witnessed clock-triggered run. The cleanup inventory records the
  routine and disabled state. Persisted drafts remain pending. A separate
  in-memory approval exercise uses D07's active `PAYCHK-03` fixture and labels its
  recorded decision synthetic; it is neither a human click nor a payment release.
- Each notebook shares one BudgetGuard across its Claude calls (USD 0.50,
  at most four requests, output bounded to 1,024 tokens per request). Hosted
  compute, GPT memory and voice charges are separate meters: report measured
  usage and pricing evidence, or explicitly say their dollar ceiling cannot yet
  be calculated. A token-only estimate is never presented as total service cost.
- The current team plan permits source publication with **live run pending (T24)**.
  Offline tests and source audits do not satisfy end-to-end acceptance. T24 must
  verify every required live outcome before release; source publication cannot
  turn a missing receipt into a passed control.

## Resumed implementation evidence (2026-12-15)

T43 (hosted), T44 (memory) and T46 (voice) verify the recovered T37-T39 slices.
The coordinator closed the earlier slice tasks as integrated; these validation
scopes do not duplicate their work.

- Hosted runtime now performs a fixed toolbox arithmetic invocation and checks
  the result independently. Discovery alone was insufficient. It minimizes the
  two fixture identities and exposes staged pricing without a model call.
- Draft50 binds its guard to actual hosted pricing, uses the shared tenant-pinned
  credential and disables automatic retries. During manual dispatch it replaces
  the cron with a one-day-future timer, then restores the original disabled cron.
  This prevents an extra 08:00 invocation during the manual proof.
- Memory validation uses two separate interpreter processes, preserving remote
  operation IDs and uncertain-effect boundaries. It proves local persistent-disk
  recovery only, not a hosted multi-machine state store.
- Voice validation counts only gate events from the live exchange, serializes
  explicit VAD null, and reads back the latest agent release. Positive step-up
  remains a separate local synthetic fixture.
- At the earlier checkpoint, all four drafts remained outside publication. This
  resume recovers them into notebooks_src and prepares the generated notebooks,
  with live run pending (T24) in all learner and facilitator evidence.
- J306 timed out after 984 seconds with 52 progress markers but no final pytest
  verdict or failure traceback. Ruff was not reached. These are incomplete
  checks, not passes. Full gates, live runs and independent review remain open.

# T24 validation and release plan

Prepared 2026-12-16 UTC. This is a plan, not a validation receipt. Phase 1 makes
no live calls and runs focused offline checks only. The release remains pending.

## Entry conditions and scope

Phase 2 starts only after **every other upgrade-plan task is approved**. Check the
current AgentBus task states, rather than inferring approval from a commit or an
author's report. In particular, the refreshed notebooks, all new lab folders,
notebook 62, facilitator run sheets, probes, diagrams and deck must be integrated.
At plan preparation, the working tree had source specs 01–61; the missing 62 is
an entry condition, not an allowed omission.

Bind validation to a committed candidate: record commit/tree hashes, the lockfile
hash, catalog, notebook/spec hashes, imported workshop helper hashes, dataset
hashes and exact interpreter/SDK versions. Use a clean export to exclude other
agents' unfinished work. The manifest must contain exactly one current published
notebook for each number 01–62, matching specs and catalog entries. Do not rely on
the runner's recursive discovery count, which can include another local export.

Read the current task inbox, team plan, compatibility evidence and private T15,
T16, T18, T19, T20 and T21 handoffs before any effect. Use only the mapped project,
its signed-in identity and project-scoped receipts. Confirm its actual endpoint
read-only; public evidence uses `<your-foundry-resource>`, `<project>` and
`<subscription-id>`. Do not change Azure CLI's default subscription.

Acquire `validation-slot` after higher-priority work finishes. Lease the mapped
automation browser separately only if needed. Run long commands with AgentBus
`start_job`; set `waiting_for: {job: ...}` when no independent work remains.
Project job wrappers first check `agentbus is-enabled <repo>` and exit when it
returns 1. Checkpoint operation IDs and receipts before a run deadline. One
notebook or probe runs at a time; no load tests or concurrent evaluator batches.

## Dispatch order and per-notebook limits

Run notebook numbers in ascending order, with 62 last. Provision a prerequisite
once, record its operation ID and reconcile uncertain outcomes before retrying.
Do not restart a notebook just to repeat a successful mutation. Each notebook
gets one initial attempt; a corrected retry is a separate, journalled attempt
using the remaining reserved allowance. It never erases the failed attempt.

Use Haiku 5.5 for the `small` role, Sonnet 5.5 where the lesson requires it and
Opus 5.5 only for its explicit feature comparison. GPT controls/judges must be
GPT 5.5 or later. Resolve deployment **model/version**, not its friendly name.
Never downgrade to make a gated service work. Embeddings remain
`text-embedding-3-large` where the service requires them.

The following USD amounts are **Claude planning ceilings for one attempt**, not
measured costs, invoices or service-wide billing caps. Requests count all actual
model sends, including subagents, negative probes and application retries. `S`
means an explicit source guard was found during this plan's inspection; the
dispatch audit must still verify every call goes through it. `P` is a proposed
cap that must be implemented and tested before dispatch. Multiple source guards
are added, not mistaken for one shared cap. Lower existing caps remain in force.

| Notebook | Lesson / execution order | Claude USD | Model sends | Basis / additional condition |
| --- | --- | ---: | ---: | --- |
| 01 | Hosting and capacity probe | 0 | 0 | Control-plane reads; record live response |
| 02 | First call | 0.05 | 4 | P; small synthetic sample |
| 03 | Token counting | 0.05 | 4 | P; count-token operations recorded separately |
| 04 | Failure modes | 0.05 | 8 | P; include unexpected accepted negatives |
| 05 | Improving the prompt | 0.05 | 4 | S |
| 06 | Prompt contracts | 0.05 | 4 | S |
| 07 | Cache ordering | 0.05 | 6 | S; retain write/read token meters |
| 08 | Long context | 0.05 | 4 | S; preserve the lesson's minimum context |
| 09 | Regression cases | 0.05 | 5 | S |
| 10 | JSON from prompt | 0.05 | 4 | P |
| 11 | Tool schema enforcement | 0.05 | 4 | P |
| 12 | Enums and validation | 0.05 | 4 | P |
| 13 | Batch extraction | 0.074 | Input row count | S; freeze and record finite fixture row count |
| 14 | Vision and images | 0.10 | 4 | P; charge image input in projection |
| 15 | PDF documents | 0.10 | 4 | P; bound pages and model input |
| 16 | Citations | 0.10 | 4 | P; native citations and negative controls |
| 17 | Search result blocks | 0.10 | 4 | P |
| 18 | Thinking and effort | 0.08 | 8 | S; explicit per-model comparison |
| 19 | Streaming | 0.08 | 4 | P; incomplete streams retain reservation |
| 20 | Prompt caching measured | 0.08 | 5 | S; cost re-measure anchor |
| 21 | Token counting and limits | 0.08 | 6 | P; expected rejections must be classified |
| 22 | Client tools | 0.11 | 6 | S; 0.08 main + 0.03 tool-search guards |
| 23 | Parallel and tool choice | 0.08 | 3 | S; bounded tool fan-out |
| 24 | Approval before action | 0.08 | 5 | S; no fabricated human approval |
| 25 | Tool errors and limits | 0.16 | 18 | S; two 0.08 guards; turn limit 3 on ceiling demo |
| 26 | Prompt injection | 0.08 | 8 | S |
| 27 | PII and redaction | 0 | 0 | Local by design; assert no model send |
| 28 | Grounding and citation evaluation | 0.08 | 3 | S |
| 29 | Refusals and safe completion | 0.08 | 1 | S |
| 30 | Agent SDK on Foundry | 0.50 | 16 | P aggregate; retain existing 0.12 SDK session caps |
| 31 | Custom tools and MCP | 0.50 | 16 | P aggregate; retain existing 0.12 SDK session caps |
| 32 | Permissions and hooks | 0.50 | 16 | P aggregate; test denial without granting access |
| 33 | Sessions and subagents | 0.50 | 16 | P aggregate; subagents share reservation |
| 34 | Claude agents in Foundry | 0.50 | 12 | P; GPT control reservation separate |
| 35 | Toolbox and skills | 0.50 | 8 | P; storage/MCP prerequisite, sandbox meter separate |
| 36 | Hosted Claude agent | 0.50 | 8 | P; hosted compute and SDK sessions separate |
| 37 | Long-running Claude | 0.20 | 20 | S; reserve compaction and answer passes separately |
| 38 | Toolbox for Claude | 0.50 | 8 | P; bounded iterations, sandbox reservation separate |
| 39 | Skills over MCP | 0.50 | 8 | P; resolve storage prerequisite before model sends |
| 40 | Read-only banking MCP | 0.01 | 2 | S; preserve prior receipt; current full run required |
| 41 | Foundry IQ citations | 0.25 | 2 | S; current full run; Search meter separate |
| 42 | Document ACLs | 0.25 | 2 | S; exact permitted sets and fail-closed negatives |
| 43 | Content Understanding review | 0.25 | 2 | S; GPT support, CU pages and GPT meters separate |
| 44 | Web IQ adverse media | 0.25 | 2 | S; local provenance mode is not Web IQ retrieval |
| 45 | Agent Framework Claude | 0.0601 | 11 | S sum: 0.05 main, 0.01 negative, 0.0001 denial-only |
| 46 | AML-to-SAR workflow | 0.03 | 3 | S; human decision remains explicit |
| 47 | Harness research | 0.16 | 17 | S; main and capped-demonstration guards |
| 48 | A2A KYC | 0.06 | 11 | S; orchestrator and reviewer guards summed |
| 49 | Hardened hosted Claude | 0.50 | 4 | S; reconcile remote per-request and compute limits |
| 50 | Routines and approval | 0.50 | 4 | S; no unattended recurring schedule |
| 51 | Resilient case agent | 0.50 | 4 | S; reconcile memory-store and invocation journals |
| 52 | Cascaded voice | 0.50 | 4 | S; two turns; Speech meters separate |
| 53 | Tracing and Insights | 0.10 | 2 | S; reuse external registration, verify ingestion |
| 54 | Cloud FSI evaluations | 0.05 | 3 | S; independent GPT judge/cloud reservations |
| 55 | Red teaming | 0.11 | 9 | S; negative + target guards; bound attack/judge calls |
| 56 | Release gate | 0.20 | 9 | S; hold-out scores and default-deny decision packet |
| 57 | ACS runtime policy | 0.05 | 8 | S; both policy runs share the guard |
| 58 | Agent identity and models | 0.02 | 1 | S; Audit assignments only in dedicated demo scope |
| 59 | AI Gateway | 0.01 | 1 | S; APIM capacity/session reservation separate |
| 60 | Router cost per case | 0.10 | 4 | S; reserve most expensive eligible route |
| 61 | Quota and fallback | 0.10 | 4 | S; one guard spans primary/fallback attempts |
| 62 | Front door to examiner | 0.50 | 20 | P; source and acceptance checks must exist first |

Before launch, statically enumerate required sends and loop bounds from the
final source. If a row cannot complete its learning contract within these caps,
revise that row with rationale, current rates and review evidence; do not silently
raise a guard, drop a required cell or label a budget stop a successful full run.
The 45 denial-only guard must prove it sent nothing; any unexpected send counts
against the row's reserved allowance. Record an integer row cap for notebook 13.

For proposed caps, add a shared pre-send reservation that covers all clients,
subagents and retries, with focused denial tests. A displayed allowance or an
environment variable is not enforcement. `WORKSHOP_MAX_USD_PER_RUN` does not
override explicit notebook guards or add guards to raw SDK calls. The generic
client currently defaults to five retries; configure live validation clients
with `max_retries=0`, or prove every permitted retry reserves worst-case spend
before sending. Do not rely solely on an after-response `record()` call.

Reserve full `max_tokens`, measured/upper-bound input, cache writes, long-context
tiers, thinking and Data Zone uplift where applicable. Keep uncertainty reserved
after timeouts or interrupted streams. Before a retry, reconcile server operation
IDs and prior journals; never assume an unknown outcome consumed zero tokens.
Back off on 429 and pause the notebook; do not saturate shared reviewer capacity.

For each required GPT judge/control, plan at most eight serial sends and USD 1.00
per notebook attempt, subject to a pre-send bound using its actual model, tier
and output limit. This is a proposed ceiling, not an existing enforced limit.
Keep embedding, CU page, Speech, sandbox, hosted compute, Search, APIM and Web IQ
meters in separate reservations: record current region/SKU rates and finite
quantity bounds before invoking them. If the service cannot bound a scan or
exposes no usage meter, document that gap and resolve it before claiming the run
was cost-bounded. No absent meter is entered as zero.

## Runner procedure and evidence

Use a unique manifest entry and AgentBus job per notebook. Confirm the exact
relative path matches one notebook before invoking:

```text
python scripts/run_notebooks.py --match <exact-relative-notebook-path> --timeout 180
python scripts/check_executed.py --match <exact-relative-notebook-path> --require --require-network
```

The pending runner update adds a separate startup timeout; verify that update
is integrated, then select 120 seconds within its supported 1–600 second range.
The runner's `--timeout` is **per
cell**, not an overall deadline or money cap. Start with a 15-minute job deadline
per notebook; allow up to 30 minutes for a documented asynchronous service
operation after verifying its polling/deadline limits. A job timeout does not
cancel a remote operation: reconcile that operation before any retry. The runner
continues through failures if handed many notebooks, hence the one-entry jobs.

The runner writes `.artifacts/executed/<relative-path>` and overwrites that path
on another attempt. Preserve each attempt immediately under
`.artifacts/t24/<UTC-run-id>/<NN>/`, including the executed notebook, stdout,
stderr, metadata and hashes. Keep canonical executed output for the final audit;
do not mix stale notebooks from earlier layouts into its inventory. Preserve
older evidence in a separate archive instead of deleting it.

For every notebook record:

- UTC start/end, candidate and source/helper/dataset hashes, job ID, command,
  Python and installed SDK versions, execution counts and terminal status.
- Mode (real service, local by design, documented fallback), actual deployment
  model/version, API version, region and tier; sanitize public identifiers.
- Each send's request/operation ID privately, final state, retries, input/output,
  cache read/write and thinking usage where exposed; mark missing usage unknown.
- Configured rates, rate-source date, Data Zone/long-context modifiers, reserved
  amount and token-derived USD estimate. Record ancillary meter quantities and
  estimates separately. An estimate is not the Azure invoice.
- Exact positive output, negative-control outcome, skipped cells, truncated
  answers, model factual errors and unresolved external operations.
- Created/reused resource IDs privately, ownership, retained state and the
  corresponding sanitized cleanup inventory row.

`check_executed.py` is a marker heuristic: it does not prove the response was
fresh, require all 62 current entries, or fail merely because a required path was
skipped. Independently compare the manifest to all 62 expected paths, verify
hashes/dates, inspect execution counts and required cell outputs, and corroborate
network markers with actual response/operation receipts. Require zero uncaught
errors and no omitted required live path. Notebook 27 is local by design;
notebook 01 needs real control-plane evidence without spending model tokens.
A caught expected rejection passes only with the expected status and condition;
auth errors, arbitrary HTTP 400s, truncation or a fallback are not substitutes.

Preserve the successful recent notebook 40 and 41 receipts called out by their
owners and reconcile their known operations before dispatch. They inform
readiness and protect against duplicate provisioning, but do not substitute for
the required final sequential run of **all 62 notebooks**, including 40 and 41,
against the integrated candidate. Capture those new attempts separately. Every
row in the final ledger requires a current full notebook-runner receipt; a
retained earlier run, direct-cell check or unit test is insufficient.

## Prerequisite and known-gap register

Resolve these from the latest receipts before the affected notebook; do not
repeat a failed provisioning route without new evidence:

| Area | Required disposition before a live-readiness claim |
| --- | --- |
| Locked notebook environment | Reconcile the clean-checkout notebook-server requirement: the earlier candidate supplied a kernel/runner but `validate-config` required a server. Verify the final locked environment passes without an unrecorded local install |
| 35 / 39 Skills | Resolve recorded storage upload/registration failure; complete pinned skill loading and inference |
| 38 Toolbox | Complete current SDK path, signed snapshot, trusted-host denial and tool-search controls; preserve the failed earlier diagnostic |
| 42 ACLs | Test exact teller/credit source sets and missing-claim/denied-reference controls; synthetic ACL principals do not prove two-user authentication |
| 43 CU | Verify service `supportedModels` and deployed GPT 5.5+ version before analyzer creation; old-model history is not current support |
| 44 Web IQ | Keep local provenance exercise separate from unverified entitlement, profile binding and actual Web IQ retrieval |
| 49–52 hosted/voice | Reconcile deployments, egress policy, routines/memory and speech usage; a registration alone does not prove invocation |
| 53 telemetry | Reconcile existing external registration; prove complete answer, ingestion and Insights result, with no sensitive content export |
| 54 evaluation | Fix/recheck independent evaluator configuration copies before a paid retry; preserve unknown previous judge outcomes and storage gap |
| 55 red team | Verify isolated Linux dependency installation and a nonempty scored scan, with all target/attack/judge calls bounded |
| 56 release gate | Produce actual held-out scores and optimizer provenance where required; test denial without inventing approval |
| 60 router | Preserve quota-exhaustion receipts; documented application routing is not service-router validation |
| 62 capstone | Require integrated spec, generated notebook, run sheet, finite budgets and end-to-end acceptance evidence |

An approved built/offline lab may still have pending live evidence. Publish that
distinction in the report and deck. No task approval converts an unsupported
service path into a successful live observation, and v0.2.0 remains gated by
T24's required notebook results.

## Re-measure costs and refresh probes

Build a dated probe ledger from compatibility YAML, probe docs and run sheets.
Re-run every probe older than 14 days at the release candidate date, plus any
probe invalidated by changed code/SDK/model behavior. An unavailable service
stays pending with its exact failure and attempted routes; do not advance
`last_verified` or `next_review` on documentation review alone. Regenerate
compatibility and concept tables after updating authoritative evidence.

Re-measure the 10-complaint anchor, golden path, caching and Agent SDK cold/warm
usage on the current 5.5 deployments. Retain original fixture identities and
prompt hashes; record input/output/cache tokens, latency, retries, response
quality and per-case cost. Keep Sonnet and Haiku measurements separate, and
label a price-only projection as a projection. Update the cost model, notebook
footers, facilitator estimates and deck from these receipts. Never present
older-lineup token counts repriced at new rates as a new measurement. Include
failed/unknown attempts separately from the successful-run cost.

## Final offline, site and presentation checks

On the integrated candidate, run the full unit/contract suite and applicable
gates separately on Python **3.11, 3.13 and 3.14**, from locked environments:

```text
python -m pytest tests/unit tests/contract -q
python -m ruff check .
python -m mypy src/fsi_workshop
python scripts/render_matrix.py --check
python scripts/render_concepts.py --check
python scripts/render_readme.py --check
python scripts/build_notebooks.py --check
python scripts/build_notebooks.py --lint
python scripts/check_coverage.py --strict
python scripts/check_links.py
python scripts/check_executed.py --require --require-network
```

Also run the repository's lock/export drift, `.pth` and dependency-security
checks for the main and governance environments, then `pip-audit` with dated
JSON receipts and concrete dispositions for every finding. Use the actual
interpreter and installed distributions in evidence; an unavailable version is
a missing matrix result, never an inferred pass. Record optional skips and
confirm none bypasses a release requirement.

For the site, use the lockfile (`npm ci`) and record Node/npm versions, then
`npm test`, `npm run build`, `npm run build:facilitator` and `npm run test:e2e`.
Inspect the rendered hub, board/import-export, notebook pages, run sheets,
diagrams and customer/facilitator boundary at desktop and mobile widths. Run
accessibility checks and inspect the actual images for clipping, labels,
contrast and prose equivalents. Keep the private facilitator build unpublished.

Add/update the deck's readiness slide from the final ledger: candidate/date,
verified notebook count out of 62, current 5.5 models, readiness and outstanding
conditions, cost measurement date and required services. Show a blocked or
pending count honestly; do not use a green-ready claim until the gate passes.
Render and inspect the slide at presentation size alongside the final diagrams;
verify any delivered audio/video is playable and matches the current behavior.

## Report, inventory and release handoff

Update `scripts/validation_report.py` before regeneration: it currently embeds
September's 36-notebook observations. Preserve those as dated history and derive
the new live section from the current 62-row receipt ledger, including versions,
mode distinctions, costs and limitations. Run the generator to produce
`WORKSHOP-VALIDATION-REPORT.md`; do not hand-type passing gate rows. Preserve each
Python matrix receipt and identify which environment generated the report.

Inventory the mapped resource groups and workshop-prefixed groups **read-only**
against `docs/delivery/cleanup.md`. Include resources, deployment models/versions,
agent/toolbox/skill versions, Search objects, analyzers, routines, memory stores,
role assignments and exact ownership where applicable. Resolve the task's
historical resource-group label through the current project map rather than
querying another project. List only: never execute the page's deletion examples.
Record retained billed resources, no-idle-cost registrations, failed creates,
unknown operations and manual cleanup ownership; do not claim anything was
removed. Keep exact IDs in ignored receipts and public rows sanitized.

After live and offline acceptance, add the v0.2.0 CHANGELOG entry, bump both
`pyproject.toml` and `src/fsi_workshop/__init__.py`, reconcile locks/exports if
needed, audit NOTICE source licenses/paths/SHAs, put the Workshop hub link at the
top of README and prepare the local draft `docs/agentbus-pr-description.md`.
Keep it excluded from Git. The lead uses it as the PR body. The draft
states behavior, validation receipts and remaining limitations without turning
built-only evidence into live claims. Recheck links and version consistency.

Stage only owned paths, inspect the staged diff for environment identifiers and
secrets, and commit under the Git leases. Request a T24 review with the complete
requirement-to-evidence ledger and dispositions. Do not push or tag; the lead
handles those after the release gate and Kapil's approval. Phase 1 ends after
its scoped commit/review note and waits for the Phase 2 entry conditions.

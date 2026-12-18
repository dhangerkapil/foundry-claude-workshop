# Release evidence for 0.2.0 on 18 December 2026

The [validation report](../../WORKSHOP-VALIDATION-REPORT.md) lists the limits
of each delivery claim. Of 62 exercises, 61 are accepted. Notebook 39 failed
its credit draft check. Notebook 52's Claude usage came from service logs,
because its realtime responses reported only speech meters to the client.

## 18 December follow-up

### 39 · Separate basic project

The [basic setup](../delivery/skills-prerequisites.md) used Microsoft-managed
storage and the existing Sonnet 5.5 deployment. J924 provisioned the new
account, project and account-scoped Foundry User assignment. J926 created a
disposable synthetic skill, checked version 1 and its package, removed it and
confirmed a 404. The probe made no model requests. J937 and J944 independently
matched both procedure bodies over MCP against the reviewed text at toolbox
versions 1 and 2. See the [retained inventory](../delivery/cleanup.md#notebook-39-basic-project).

J943 ran the committed notebook on `3064a6b` once. The expected unsupported
parameter returned HTTP 400. Both toolbox versions passed the pin checks.
The credit request loaded the approved revision 2 procedure. The next response
reached 600 output tokens without the human-review label. No SAR inference
followed. The failure appeared in standard error. Both the runner and the
executed-output checker exited 1. The empty notebook error list cannot
establish a pass. Subsequent draft instructions and completion checks have
no live model validation. A separate check used the actual revision 2
MCP reads and simulated model responses for both drafts. It verified the
request limits, approval handling, completion check and per-turn accounting.

J946 checked the attempt hashes and two distinct successful response IDs.
Sonnet used 2,129 input and 74 output tokens, then 2,568 input and 600 output
tokens, with no cache usage. At USD 2 per million input tokens and USD 10
per million output tokens the failed attempt cost USD 0.016134. Private
receipts are in `.artifacts/t115/` as `infra.json`, `probe.json`, `mcp.json`,
`mcp-v2.json` and `receipt39.json`.

### 50 · Original manual dispatch

J821 ran on `15cbece` on 17 December. The archived notebook records one
completed manual dispatch and a disabled schedule. The stored dispatch
body returned HTTP 403. No new dispatch was made. J932 retrieved 15 service
events in the original 19.54003-second cell window. J945 reconciled the
charge after the following checks.

1. Match the archived routine run and dispatch IDs to the recorded response
   ID and agent name. Resolve the agent's principal from the creation record.
2. Require exactly one dispatch of that routine, one successful Messages
   request and one matching usage event by correlation ID. Check the agent
   identity on the request, usage and storage operations.
3. Require one response creation and one successful write to the exact
   response path in that project, followed by a successful routine poll.
   Reject partial queries, competing matches and events out of order.
4. Exclude the earlier configuration read and the later foreground draft by
   time and response ID. The draft has its own stored usage record.

The dispatch used 530 input and 800 output tokens on Haiku 5.5. It reached the
output limit. Content and possible truncation remain unknown. The separate
draft used 530 input and 735 output tokens. The measured USD 0.0008735 covers
both. This result does not validate a clock trigger or authenticated approval.

Facilitators with the private originals can reproduce both the service log
check and the 57-entry ledger total of USD 0.76407231 offline.

```sh
python scripts/verify_routine_dispatch.py --evidence-dir .artifacts/t115/evidence50
python scripts/validation_report.py --sweep-summary .artifacts/t24/phase2/live/sweep-30-62-ledger.json
```

The previous USD 0.0017 dispatch reservation was replaced with USD 0.000453.
The ledger retains earlier attempts, including the earlier voice reservation.
The latest 52 attempt, J935, adds USD 0.001392 reserved. Keep response bodies,
service identifiers and raw receipts private.

### 52 · Realtime cascade usage from service logs

J935 ran on `15795c8` once, on 18 December. The caller exchange, step-up
denial, HTTP 400 negative test and replay check passed. Both realtime responses
recorded their response IDs, but the realtime client received only speech
meters, so the notebook's own usage check failed closed and the runner and
output check exited 1. No further live run was made.

A read-only AzureDiagnostics query on the Foundry account then covered the
exchange cell. Each of the two voice `ResponseDone` rows carries the response
ID and the Anthropic usage. For each, exactly one Anthropic messages call with
HTTP 200 lay inside the response's request-to-response interval, with no
other Anthropic call overlapping it, and its correlated usage event named the
same caller and the same tokens. No other usage event from that caller fell
in the surrounding two minutes. Haiku 5.5 used 725 input and 84 output tokens
(52 of them thinking), then 788 input and 67 output tokens, with no cache
reads or writes: USD 0.0002268 at the configured rates. That replaced the
USD 0.001392 reservation. The check fails closed on any missing, extra or
disagreeing row. Private exports and the verifier are in `.artifacts/t114/`.
J935 ran the earlier strict usage check. The shipped notebook reports
unexposed usage instead of raising, keeping each reservation; that change has
only offline tests.

## Reconcile a result

1. Use the commit, UTC date and receipt reference in the results table.
   Each selected attempt used a committed candidate. Historical failures
   remain in the private record.
2. For 01 to 04, find the named directory under
   `.artifacts/t24/phase2/attempts/`. For 05 to 62, open
   `.artifacts/t24/phase2/live/NN.json` and follow `attempt_dir`.
   For 53 and 62, use the later `.artifacts/t111/NN/` receipt, outcome,
   usage and cleanup files. The original attempts retain their outcomes.
3. Compare the Git blob at the cited commit with the source SHA-256 in
   `receipt.json`. Check the executed file against `evidence_sha256`, then
   compare its code cells with the committed notebook. Check the signed-off
   outcome separately from the runner exit. The wrapper can exit nonzero
   while it waits for assessment. Notebook 49 has a separate lead decision.
4. The private reconciliation in `.artifacts/t24/phase2/release-1217/`
   holds the row mapping, hashes, output check, inventory and probe receipts.
   Keep raw output, account identifiers, transcripts and deployment data
   out of the public repository.
5. For the 17 December wording update, compare the notebooks at that date to
   `8b6c4f7` with only Markdown source text removed. All 345 code cells and
   the remaining notebook fields match. The comparison in
   `.artifacts/t24/f298/notebook-comparison.json` separately checks the
   61 execution records. Against those originals, 01 to 36 match exactly
   after newline normalization, 37, 38 and 40 to 61 have prose edits only,
   and 62 has the previously documented offline code change. The updated
   Content Understanding prerequisite message changes no model selection
   or request logic. No notebook was executed again for these edits.

## What the 17 December checks covered

| Check | Record | Scope |
| --- | --- | --- |
| Notebook evidence | J884 | Matched 61 executed notebooks to their Git blobs and checked outputs, cell completion and reviews. The independent path comparison resolved every published path. The isolated output checker had only the saved outputs and checker script, so its path discovery alone could not locate the source tree. |
| Execution and cost | T101, J876, J878 | The 55 ledger entries for 30 to 62 on 17 December totalled USD 0.74779331. The 18 December reconciliation above supersedes this figure. |
| Python | J684, J888 | The original three locked installations and 17 December checks of the updated code and catalog. The 3.13 report generator ran on a clean export. The other two used the lead's full gate script. |
| Site | J685, J890 | The lockfile and package manifest matched the clean install. Both site editions and all 32 site unit tests ran. |
| Browser | J883, J887 | The earlier J685 customer build passed 15 desktop checks. One page timed out, then browser connections timed out. Remaining desktop and mobile checks are unverified. |
| Dependencies | J641, J691 | The audited Python requirements and site lockfile still match. The npm audit reports six moderate advisories affecting Astro and its dependencies. Recheck compatible fixes and rerun the site suite before publication. |
| Inventory | J880 | [Read-only group, resource and deployment listings](../delivery/cleanup.md#inventory-on-17-december-2026). No deletion or policy change. The dated project-object checks remain separate. |

## Refresh of observations older than 14 days

Eleven earlier entries needed new evidence using a 3 December 2026 cutoff.
The [compatibility matrix](../compatibility.md) distinguishes the scope of
each observation. Claude model calls used version 2 on Azure. A probe of a
related operation cannot establish an untested feature.

| Capability | Date in December | Observation |
| --- | --- | --- |
| `token-counting` | 16 | Notebook 21 matched 1,698 counted input tokens to the response usage. |
| `effort` | 16 | Notebook 18 compared all three 5.5 models at low effort. Only Haiku ran the full effort sweep. |
| `sampling-controls-current-models` | 16 | Notebook 04 observed the SDK error and all four service refusals. |
| `prompt-caching` | 16 | Notebook 20 read the stable prefix. The one-hour request hit the existing cache. |
| `prompt-cache-invalidation` | 16 | A one-character edit triggered a fresh write in notebook 20. |
| `agent-skills-api` | 17 | J886 received HTTP 200 for the read-only Anthropic Skills list API. No package was created. The old 500 has ambiguous attribution. The [Foundry project upload](../delivery/skills-prerequisites.md) is a separate operation. |
| `foundry-hosted-agent-code-deployment` | 17 | Notebook 36 invoked both existing hosted containers. It skipped the optional deployment cell. A fresh deployment remains untested. |
| `agent-sdk-query-entry-point` | 17 | Notebook 30 completed both native sessions on Opus. |
| `agent-sdk-cost-usage-reporting` | 17 | The two sessions reported cold and warm usage with 14,996 cache tokens. |
| `foundry-responses-api-claude` | 17 | Notebook 34 completed four new-surface runs. Legacy creation succeeded and the legacy run failed. The GPT contrast was recorded earlier. |
| `foundry-hosted-agent-claude-agent-sdk` | 17 | Container logs for 36 recorded a six-turn session and the SDK total. Individual token counts were unavailable. |

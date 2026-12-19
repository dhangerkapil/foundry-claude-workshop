<!-- Generated from scripts/validation_report.py, dated candidate receipts and the private release reconciliation. -->

# Workshop validation report

**0.2.0 · 18 December 2026.** **61 of 62 notebooks are
accepted.** Notebook 39 failed its draft check. Service logs resolved the
usage questions for 50 and 52.
The [individual results](#current-notebook-execution-receipts)
distinguish live service calls, local controls and later offline fixes.

## Release checks

The Python matrix used exported tree `d276efa30606` and the locked
environments from 16 December. The lock and package manifest matched each
environment. The release report and evidence register were assembled
afterward. The [December evidence register](docs/probes/t24-phase2-checkpoint.md) identifies the checks and their inputs.

| Python | Tests passed | Skipped | Source checks | Executed output in clean export |
| --- | ---: | ---: | --- | --- |
| 3.11.18 | 2,078 | 1 | Passed | Skipped |
| 3.13.18 | 2,078 | 1 | Passed | Skipped |
| 3.14.10 | 2,078 | 1 | Passed | Skipped |

The skipped test covers Windows path translation. The clean exports exclude
private notebook output. The 17 December check passed on the 61 archived
outputs and required network markers. It predates the later runs of 39 and 52.

- **Runtime.** The 3.13 environment used fsi-workshop 0.2.0, anthropic 2.18.0,
  azure-ai-projects 2.12.0, claude-agent-sdk 0.2.190, agent-framework-core
  1.27.0, pytest 9.2.0, Ruff 0.17.6 and mypy 2.4.1.
- **Site.** Node 22.24.0 and npm 10.9.9 passed all 32 site unit tests.
  The customer and facilitator editions built 199 and 262 pages respectively.
- **Browser coverage.** On 18 December, GitHub Actions ran all 82 Playwright
  checks in Chromium on the release branch, on desktop and a mobile profile:
  80 passed, and the 2 mobile-only checks were skipped on desktop. The checks
  include board export and the automated accessibility checks. A clean WSL
  run on the same branch matched: 39 desktop and 41 mobile checks passed.
  No site-wide accessibility certification is claimed.
- **Dependencies.** On 16 December, pip-audit 2.10.1 reported no known
  vulnerabilities in the checked-in and regenerated workshop and governance
  requirements. Those inputs are unchanged. On 18 December, npm audit reported
  six moderate advisories, all from `css-what`, and none rated high or
  critical. They affect only the static site's build. npm's only fix is a
  semver-major Astro change, so the lockfile is unchanged. See the
  [changelog's known issues](CHANGELOG.md#known-issues).

## Current notebook execution receipts

**61 accepted and one failed.** The 16 to 18 December checks
covered all 62 published notebooks. Use the run sheets for prerequisites
and the [probe register](docs/probes/t24-phase2-checkpoint.md) for what
each check established.

| Defer or qualify | What happened | What a facilitator can show |
| --- | --- | --- |
| **39 · Failed** | The [basic project](docs/delivery/skills-prerequisites.md) served both pinned procedures over MCP. Sonnet loaded the approved credit procedure. Its next response reached 600 output tokens without the required `DRAFT FOR HUMAN REVIEW` label. The check stopped execution before SAR drafting. | Demonstrate steps 1 to 5 only. Two responses used 4,697 input and 674 output tokens (USD 0.016134). The revised draft instructions and clearer error reporting have only offline coverage. |
| **50 · Accepted** | On 18 December, the [service log check](docs/probes/t24-phase2-checkpoint.md#18-december-follow-up) uniquely matched the original 17 December dispatch to 530 input and 800 output tokens (USD 0.000453). The separate draft used 530 input and 735 output tokens (USD 0.0004205). | Show manual dispatch and the synthetic approval control. The dispatch reached the output limit. HTTP 403 prevented body review, so content and possible truncation remain unknown. The exercise establishes neither clock execution nor authenticated approval. |
| **52 · Accepted** | The 18 December re-run (`J935`) completed the caller exchange and denial checks and recorded both response IDs. The realtime client received only speech meters (42 audio input tokens, then 238 audio output tokens), so the notebook's own usage check failed closed and the run exited 1. A [service log check](docs/probes/t24-phase2-checkpoint.md#18-december-follow-up) then bound each response ID to exactly one Anthropic call inside its interval and its correlated usage event: 725 input and 84 output tokens, then 788 input and 67 output tokens, with no cache reads or writes (USD 0.0002268). | Explain the local step-up. The service logs, not the realtime client, carry the Claude usage. J935 ran the earlier strict check, which raised. The shipped notebook reports instead: it prints each response ID, notes that Claude usage was not exposed and keeps the USD 0.000696 reservation per response, and still raises on missing IDs or malformed usage. That change is tested offline only. The USD 0.001392 J935 reservation was released. |

### How to read the evidence

The runner used Entra ID, Python 3.13.18 and committed candidates. Notebook
39 used the separate basic project for Skills and the existing Sonnet deployment.
The team retained earlier failures when a correction received a separate
authorized attempt. Each row below cites its own run.
Acceptance covers that exercise and the conditions described here.

- The 17 December audit is an archived snapshot. It matched the 61 executed
  copies of that date (including 52's `J845` run on `1a73efa`) to the recorded
  Git blobs, code cells and output hashes. In those copies all code cells
  executed without an uncaught error. The combined
  `scripts/check_executed.py --require --require-network` check returned 0 on
  those 61 copies. The checker exempts 01 and 27 from its text-based network
  check. Notebook 01 made control-plane reads and 27 ran locally. The later 39
  runner and output check both exited 1.
- The audit does not cover replacement runs made after it. Notebook 52's
  selected run is `J935` on `15795c8`: its output check reports 7 cells run,
  1 error and 0 skipped (the notebook's usage check raised `VoiceLabError`),
  and the runner and output check both exited 1. Four of its seven code cells
  differ from `J845`'s, and the executed cells match `15795c8`. Row 52 is
  accepted on service-log evidence for that run only; `J845` stays in the record.
- In that audit, **36 of the 61 notebooks matched their run sources exactly**
  after newline normalization (01 to 36). **24 had only Markdown changes**
  (37, 38 and 40 to 61, including the earlier edits to 53; 52 here means the
  archived `J845` copy, not `J935`). Their code cells matched. The comparison
  predates the 18 December code changes.
  Notebook 62's run predates an offline change to its prompt and file-note
  export. These comparisons cover notebook files. For shared libraries, use
  the commit in each row.
- Hosted usage needs separate evidence. For 36, container logs identify the
  Messages and Agent SDK sessions. For 49, a reviewer matched eight stored
  Foundry responses before cleanup. The lead accepted that review. Only a
  transcription and later 404 readbacks remain for 49, so the original
  response bodies cannot be checked again. For 50, only the separate draft body was
  readable. Service logs supplied dispatch usage without another dispatch.
  A network marker in notebook output cannot settle these usage questions.

### What to expect in the room

| Notebook | Evidence and delivery guidance |
| --- | --- |
| 18 | Allow time for output-token pacing. One 8,000-token request waited 57 seconds. Haiku ran the effort sweep. The low-effort comparison also ran on Sonnet and Opus. |
| 22 | Objective 4 ran live. Regex search selected a deferred client tool. The USD 0.03 search guard reserved ten copies of the full input plus one output cap, assuming **at most 10 sampling passes**. The SDK cannot enforce this limit. The response did not report a count. If more than ten are reported, stop, retain the unknown reservation and record the result without a pass. |
| 34 to 36 | The legacy Claude run failed as expected with `invalid_deployment`. Four current agent runs completed. The GPT comparison was a recorded reference. Notebook 35 completed a grounded MCP call. The hosted agent in 36 uses `max_retries=0`. Both existing containers ran. The optional deployment cell was skipped. |
| 37 and 38 | The long case ran with pacing on the 50,000 input-token-per-minute pool. No server compaction occurred. The larger 200,000 ITPM path remains unverified. The interpreter in 38 returned the same signed movement as the independent calculation, 10,968,202 cents. |
| 42 to 44 | Access filtering used synthetic principals. Content Understanding used GPT-5.5 support. Claude reviewed a local fixture for 44. Web IQ retrieval remains unverified. |
| 48 and 49 | A2A used in-memory transport. Enforced egress blocked Application Insights in 49. Use the stored-response result when explaining that hosted run. |
| 53 to 56 | On the follow-up, one root, one chat and one tool span arrived. Insights analyzed one trace and created zero insights. The local SDK evaluation, local scan and held-out exercise ran. They do not establish cloud execution or optimizer provenance. The example release decision stays on hold. |
| 59 to 61 | Gateway policy checks ran locally. Direct Claude calls succeeded. Router availability and gateway enforcement remain unverified. Injected failures are simulations. |
| 62 | The hold cited CP-8 and CP-9. The 107-word SAR included all eight transaction IDs and passed grounding. The original pack also contained a reviewer aside. A subsequent offline test checks that the labelled comment stays out of the exported note. |

### Cost and capacity

The 57 entries for 30 to 62 total **USD 0.76290711 against a USD 15 stop**.
The USD 0.74918531 subtotal included the 52 re-run reservation of USD 0.001392.
Replacing the USD 0.001700 dispatch reservation for 50 with USD 0.000453
reduced that subtotal by USD 0.001247. The failed run of 39 added USD 0.016134.
Replacing the 52 re-run reservation with the USD 0.0002268 measured from
service logs reduced the total by USD 0.0011652.
The ledger includes earlier attempts and retained reservations. The table
lists only the selected attempt for each exercise.

The rule for 30 to 62 was “bounded by limits in code, checked after each turn; not metered before each send”.
Agent SDK sessions used a turn limit and a USD 0.12 session cap. The team
checked SDK results, response usage or service logs after execution. Amounts
use the configured rates or SDK-reported costs. Actual invoices can differ.

- **Ten complaints on Haiku 5.5** in 05 used 3,831 input and 1,213 output
  tokens across both prompts. The comparison cost USD 0.0009896 in total,
  about USD 0.000099 per complaint for both prompts together.
- **Haiku 5.5** wrote 1,675 cache tokens and read 1,675 on the next call
  in 20. A one-character change caused a new 1,677-token write. The
  one-hour request read an existing entry. It did not measure a one-hour write.
- **Opus 5.5** in 30 cost about USD 0.076068 cold and USD 0.004407 warm.
  The repeat read 14,996 cached tokens. **Sonnet 5.5** in 34 cost
  USD 0.046602 across four runs. In 36 the hosted Messages cost was
  USD 0.043412 and the SDK reported USD 0.0611912 without token counts.
- Totals for 04, 17, 18 and 19 are unknown. Their unresolved reservations
  are USD 0.0108452, 0.0004308, 0.0008121 and 0.000699 respectively. The
  stream in 19 reported 510 input and 366 output tokens outside the ledger.
- Separate meters include Search, interpreter sessions, hosted compute,
  voice, memory and document analysis. The unpriced analysis in 43 covered
  three pages, 3,000 contextualization tokens and 3,798 input / 44 output
  GPT tokens. The successful Insights judge in 53 is included at USD 0.14015.
  An earlier throttled judge attempt has unknown usage. See the
  [resource inventory](docs/delivery/cleanup.md#inventory-on-17-december-2026)
  before estimating delivery costs.

### Results by notebook

All dates are UTC in December 2026. Claude names denote 5.5 version 2
on Azure. GPT denotes GPT-5.5 version 2026-04-24. The first four rows use
their receipt directory as the reference. Subsequent job IDs resolve to
the private paths in the [evidence register](docs/probes/t24-phase2-checkpoint.md).
Amounts in USD are rounded to eight decimal places. “Reserved” includes
unmeasured usage.

| Lab | Date | Result | Model or mode | USD | Commit | Receipt |
| --- | --- | --- | --- | ---: | --- | --- |
| [01 hosting and capacity probe](01-messages-api/01-hosting-and-capacity-probe.ipynb) | 16 Dec | Accepted | ARM reads | 0 | `c51f551` | `01-20261216T111547508528Z` |
| [02 first call](01-messages-api/02-first-call.ipynb) | 16 Dec | Accepted | Haiku | 0.0001989 | `c51f551` | `02-20261216T111937467656Z` |
| [03 token counting](01-messages-api/03-token-counting.ipynb) | 16 Dec | Accepted | Haiku | 0.0002024 | `c51f551` | `03-20261216T112201126586Z` |
| [04 failure modes](01-messages-api/04-failure-modes.ipynb) | 16 Dec | Accepted | Haiku, Opus | Unknown | `c51f551` | `04-20261216T112417522870Z` |
| [05 improving the prompt](01-messages-api/05-improving-the-prompt.ipynb) | 16 Dec | Accepted | Haiku | 0.0009896 | `2ebf0f0` | `J689` |
| [06 prompt contracts](02-prompting-and-context/06-prompt-contracts.ipynb) | 16 Dec | Accepted | Haiku | 0.0014721 | `74afcf7` | `J711` |
| [07 cache ordering](02-prompting-and-context/07-cache-ordering.ipynb) | 16 Dec | Accepted | Haiku | 0.0008766 | `2ebf0f0` | `J692` |
| [08 long context](02-prompting-and-context/08-long-context.ipynb) | 16 Dec | Accepted | Haiku | 0.0008149 | `c51f551` | `J648` |
| [09 regression cases](02-prompting-and-context/09-regression-cases.ipynb) | 16 Dec | Accepted | Haiku | 0.0011082 | `2ebf0f0` | `J693` |
| [10 json from prompt](03-structured-outputs/10-json-from-prompt.ipynb) | 16 Dec | Accepted | Haiku | 0.0007151 | `c51f551` | `J658` |
| [11 tool schema enforcement](03-structured-outputs/11-tool-schema-enforcement.ipynb) | 16 Dec | Accepted | Haiku | 0.0003265 | `c51f551` | `J659` |
| [12 enums and validation](03-structured-outputs/12-enums-and-validation.ipynb) | 16 Dec | Accepted | Haiku | 0.0003434 | `c51f551` | `J660` |
| [13 batch extraction](03-structured-outputs/13-batch-extraction.ipynb) | 16 Dec | Accepted | Haiku | 0.0085626 | `c51f551` | `J661` |
| [14 vision and images](04-documents-and-citations/14-vision-and-images.ipynb) | 16 Dec | Accepted | Haiku | 0.0001191 | `2ebf0f0` | `J696` |
| [15 pdf documents](04-documents-and-citations/15-pdf-documents.ipynb) | 16 Dec | Accepted | Haiku | 0.0001828 | `d51a86d` | `J718` |
| [16 citations](04-documents-and-citations/16-citations.ipynb) | 16 Dec | Accepted | Haiku | 0.001403 | `2ebf0f0` | `J697` |
| [17 search result blocks](04-documents-and-citations/17-search-result-blocks.ipynb) | 16 Dec | Accepted | Haiku | Unknown | `2ebf0f0` | `J698` |
| [18 thinking and effort](05-model-behaviour/18-thinking-and-effort.ipynb) | 16 Dec | Accepted | Haiku, Sonnet, Opus | Unknown | `d51a86d` | `J719` |
| [19 streaming](05-model-behaviour/19-streaming.ipynb) | 17 Dec | Accepted | Haiku | Unknown | `d51a86d` | `J724` |
| [20 prompt caching measured](05-model-behaviour/20-prompt-caching-measured.ipynb) | 16 Dec | Accepted | Haiku | 0.000826 | `c51f551` | `J666` |
| [21 token counting and limits](05-model-behaviour/21-token-counting-and-limits.ipynb) | 16 Dec | Accepted | Haiku | 0.0002298 | `c51f551` | `J667` |
| [22 client tools](06-tool-use/22-client-tools.ipynb) | 17 Dec | Accepted | Haiku | 0.0007485 | `8a50647` | `J726` |
| [23 parallel and tool choice](06-tool-use/23-parallel-and-tool-choice.ipynb) | 16 Dec | Accepted | Haiku | 0.0004415 | `c51f551` | `J669` |
| [24 approval before action](06-tool-use/24-approval-before-action.ipynb) | 16 Dec | Accepted | Haiku | 0.0007384 | `2ebf0f0` | `J702` |
| [25 tool errors and limits](06-tool-use/25-tool-errors-and-limits.ipynb) | 16 Dec | Accepted | Haiku | 0.0003957 | `c51f551` | `J671` |
| [26 prompt injection](07-safety-and-evaluation/26-prompt-injection.ipynb) | 16 Dec | Accepted | Haiku | 0.000711 | `2ebf0f0` | `J703` |
| [27 pii and redaction](07-safety-and-evaluation/27-pii-and-redaction.ipynb) | 16 Dec | Accepted | Local | 0 | `c51f551` | `J673` |
| [28 grounding and citation eval](07-safety-and-evaluation/28-grounding-and-citation-eval.ipynb) | 16 Dec | Accepted | Haiku | 0.0006089 | `c51f551` | `J674` |
| [29 refusals and safe completion](07-safety-and-evaluation/29-refusals-and-safe-completion.ipynb) | 16 Dec | Accepted | Haiku | 0.0002548 | `74afcf7` | `J712` |
| [30 agent sdk on foundry](08-claude-agent-sdk/30-agent-sdk-on-foundry.ipynb) | 17 Dec | Accepted | Opus | 0.0804752 | `ee16236` | `J733` |
| [31 custom tools and mcp](08-claude-agent-sdk/31-custom-tools-and-mcp.ipynb) | 17 Dec | Accepted | Opus | 0.0337708 | `ee16236` | `J734` |
| [32 permissions and hooks](08-claude-agent-sdk/32-permissions-and-hooks.ipynb) | 17 Dec | Accepted | Opus | 0.0127268 | `ee16236` | `J735` |
| [33 sessions and subagents](08-claude-agent-sdk/33-sessions-and-subagents.ipynb) | 17 Dec | Accepted | Opus | 0.096683 | `ee16236` | `J736` |
| [34 claude agents in foundry](09-foundry-agent-service/34-claude-agents-in-foundry.ipynb) | 17 Dec | Accepted | Sonnet | 0.046602 | `ed43ce6` | `J739` |
| [35 toolbox and skills](09-foundry-agent-service/35-toolbox-and-skills.ipynb) | 17 Dec | Accepted | Sonnet | 0.006016 | `b894bbd` | `J768` |
| [36 hosted claude agent](09-foundry-agent-service/36-hosted-claude-agent.ipynb) | 17 Dec | Accepted | Sonnet hosted | 0.1046032 | `adfb72c` | `J753` |
| [37 long running claude](10-claude-advanced/37-long-running-claude.ipynb) | 17 Dec | Accepted | Haiku | 0.01067131 | `1a73efa` | `J840` |
| [38 foundry toolbox for claude](11-tools-mcp-and-skills/38-foundry-toolbox-for-claude.ipynb) | 17 Dec | Accepted | Sonnet | 0.003652 | `e14337c` | `J869` |
| [39 foundry skills over mcp](11-tools-mcp-and-skills/39-foundry-skills-over-mcp.ipynb) | 18 Dec | Failed | Sonnet | 0.016134 | `3064a6b` | `J943` |
| [40 read only banking mcp](11-tools-mcp-and-skills/40-read-only-banking-mcp.ipynb) | 17 Dec | Accepted | Haiku | 0.0002115 | `1a73efa` | `J842` |
| [41 foundry iq claude citations](12-knowledge-and-iq/41-foundry-iq-claude-citations.ipynb) | 17 Dec | Accepted | Haiku | 0.0005418 | `b894bbd` | `J772` |
| [42 document level acls](12-knowledge-and-iq/42-document-level-acls.ipynb) | 17 Dec | Accepted | Haiku | 0.0007476 | `b894bbd` | `J775` |
| [43 loan kyc content understanding](12-knowledge-and-iq/43-loan-kyc-content-understanding.ipynb) | 17 Dec | Accepted | Haiku | 0.0004482 | `15cbece` | `J823` |
| [44 web iq adverse media](12-knowledge-and-iq/44-web-iq-adverse-media.ipynb) | 17 Dec | Accepted | Haiku | 0.0007175 | `b894bbd` | `J776` |
| [45 agent framework claude](13-agent-framework-and-workflows/45-agent-framework-claude.ipynb) | 17 Dec | Accepted | Haiku | 0.0011126 | `b894bbd` | `J777` |
| [46 aml sar workflow](13-agent-framework-and-workflows/46-aml-sar-workflow.ipynb) | 17 Dec | Accepted | Haiku | 0.0002747 | `b894bbd` | `J779` |
| [47 harness research assistant](13-agent-framework-and-workflows/47-harness-research-assistant.ipynb) | 17 Dec | Accepted | Haiku | 0.0050954 | `15cbece` | `J822` |
| [48 a2a kyc orchestration](13-agent-framework-and-workflows/48-a2a-kyc-orchestration.ipynb) | 17 Dec | Accepted | Haiku | 0.0022361 | `b894bbd` | `J782` |
| [49 hardened hosted claude](14-hosted-and-voice-agents/49-hardened-hosted-claude.ipynb) | 17 Dec | Accepted | Haiku hosted | 0.0000337 | `0afc533` | `J816` |
| [50 routines human approval](14-hosted-and-voice-agents/50-routines-human-approval.ipynb) | 17 Dec | Accepted | Haiku hosted | 0.0008735 | `15cbece` | `J821` |
| [51 resilient case agent](14-hosted-and-voice-agents/51-resilient-case-agent.ipynb) | 17 Dec | Accepted | Haiku | 0.000517 | `1a73efa` | `J843` |
| [52 cascaded claude voice](14-hosted-and-voice-agents/52-cascaded-claude-voice.ipynb) | 18 Dec | Accepted (service logs) | Haiku voice | 0.0002268 | `15795c8` | `J935` |
| [53 claude tracing insights](15-evaluate-observe-improve/53-claude-tracing-insights.ipynb) | 17 Dec | Accepted | Haiku + GPT | 0.1405212 | `29fa31f` | `J876` |
| [54 cloud fsi evaluations](15-evaluate-observe-improve/54-cloud-fsi-evaluations.ipynb) | 17 Dec | Accepted | Haiku + GPT | 0.091564 | `15cbece` | `J827` |
| [55 red team claude](15-evaluate-observe-improve/55-red-team-claude.ipynb) | 17 Dec | Accepted | Haiku | 0.0001519 | `15cbece` | `J828` |
| [56 release gate](15-evaluate-observe-improve/56-release-gate.ipynb) | 17 Dec | Accepted | Haiku + GPT | 0.0350696 | `1a73efa` | `J849` |
| [57 runtime policy acs hooks](16-secure-and-govern/57-runtime-policy-acs-hooks.ipynb) | 17 Dec | Accepted | Haiku | 0.0008272 | `15cbece` | `J830` |
| [58 agent identity approved models](16-secure-and-govern/58-agent-identity-approved-models.ipynb) | 17 Dec | Accepted | Haiku | 0.0005377 | `1a73efa` | `J850` |
| [59 ai gateway claude](16-secure-and-govern/59-ai-gateway-claude.ipynb) | 17 Dec | Accepted | Haiku | 0.0002033 | `15cbece` | `J832` |
| [60 claude router cost per case](17-operate-and-cost/60-claude-router-cost-per-case.ipynb) | 17 Dec | Accepted | Haiku | 0.0000857 | `ec1caea` | `J852` |
| [61 quota resilience fallback](17-operate-and-cost/61-quota-resilience-fallback.ipynb) | 17 Dec | Accepted | Haiku | 0.0000747 | `15cbece` | `J834` |
| [62 front door to examiner](18-capstone/62-front-door-to-examiner.ipynb) | 17 Dec | Accepted | Haiku | 0.0018982 | `29fa31f` | `J878` |

## Offline report from Python 3.13

**9 of 10 offline gates passed.** 1 skipped for lack of evidence. Generated 2026-12-17 17:53 UTC on Linux 6.18.64.2-microsoft-standard-WSL2, Python 3.13.18.

The offline checks below run without credentials or model calls. When a private receipt ledger is supplied, the current notebook section is derived from those saved executions. Offline gates, saved execution receipts and historical observations have separate scopes; none proves that a different deployment will work.

## Offline gates

| Gate | Result | If it fails |
| --- | --- | --- |
| Lint (ruff) | PASS | Style or an unused import. Cosmetic, but it blocks CI. |
| Unit and contract tests | PASS | The config contract, budget maths, guardrails or the compatibility schema are broken. Do not run a workshop on this commit. |
| Compatibility matrix is regenerated | PASS | The published matrix no longer matches config/compatibility.yaml. The living document is lying. Run scripts/render_matrix.py. |
| Concept capability tables are regenerated | PASS | A deep dive in docs/ shows a capability table that no longer matches config/compatibility.yaml. Run scripts/render_concepts.py. |
| README navigation blocks are regenerated | PASS | The structure tree, learning path or a track index disagrees with config/lab-catalog.yaml. Run scripts/render_readme.py. |
| Notebooks match their specs | PASS | A committed .ipynb has drifted from notebooks_src. Either someone hand-edited a notebook or forgot to rebuild. |
| Notebook code cells lint | PASS | The Python inside a notebook cell has an undefined name or a syntax error. The notebook will crash mid-lab in front of a room. |
| Claimed capability coverage is present | PASS | A capability marked core or extension is not mentioned in the teaching content. Either teach it or change the matrix treatment. |
| Relative markdown links resolve | PASS | A cross-reference points at a file that does not exist. Learners will hit a 404 mid-lab. |
| Executed notebooks produced real output | SKIP - no evidence | A notebook errored during its last real run, or executed cleanly while proving nothing because every interesting cell was skipped. This reads the last execution artifacts; it does not re-run anything. |

A **SKIP** means the gate had nothing to check, not that it passed. `.artifacts/executed/` is gitignored, so a fresh clone has no execution evidence until someone runs the notebooks against a live endpoint. Run `python scripts/run_notebooks.py` to produce it, or `python scripts/check_executed.py --require` to make its absence a hard failure in CI.

No failures. Output tails for the record:

<details><summary>Lint (ruff)</summary>

```text
All checks passed!
```

</details>

<details><summary>Unit and contract tests</summary>

```text
........................................................................ [ 93%]
........................................................................ [ 96%]
...............................................................          [100%]
=========================== short test summary info ============================
SKIPPED [1] tests/unit/test_payment_controls.py:59: Windows path translation only
2078 passed, 1 skipped in 64.83s (0:01:04)
```

</details>

<details><summary>Compatibility matrix is regenerated</summary>

```text
docs/compatibility.md is up to date
```

</details>

<details><summary>Concept capability tables are regenerated</summary>

```text
15 concept tables are up to date
```

</details>

<details><summary>README navigation blocks are regenerated</summary>

```text
20 README file(s) up to date.
```

</details>

<details><summary>Notebooks match their specs</summary>

```text
all 62 notebook(s) up to date
```

</details>

<details><summary>Notebook code cells lint</summary>

```text
code cells clean in 62 spec(s)
lint passed for 62 notebook spec(s)
```

</details>

<details><summary>Claimed capability coverage is present</summary>

```text
  rate-limit-headers
  subscription-eligibility
  teardown-quota-hold
This is not automatically a defect. Procurement, regional and data-retention
facts are correctly taught as prose. It is a defect when something a learner
could run is only described.
```

</details>

<details><summary>Relative markdown links resolve</summary>

```text
checked 1072 relative links across 233 markdown files
1 anchor(s) not found (approximate check, verify by hand):
  README.md: WORKSHOP-VALIDATION-REPORT.md#cost-and-capacity
no broken relative links
```

</details>

<details><summary>Executed notebooks produced real output</summary>

```text
No executed notebooks at <clean-export>/.artifacts/executed
SKIPPED, not passed. This gate proves nothing until you run:
  python scripts/run_notebooks.py --match 02-
Pass --require to make missing evidence a hard failure (use in CI).
```

</details>

## Synthetic datasets

Measured from the committed files when this report ran, next to the inventory the generator declares. The dated row under Live validation is a separate, historical observation of the original datasets.

| Dataset | Path | Committed | Generator inventory | Labs |
| --- | --- | --- | --- | --- |
| core | `data/synthetic/complaints.jsonl` | 44 rows | 44 rows | 02-05 |
| core | `data/synthetic/kyc_onboarding.jsonl` | 24 rows | 24 rows | 10-13 |
| core | `data/synthetic/fraud_alerts.jsonl` | 30 rows | 30 rows | 22-25 |
| core | `data/synthetic/meridian_10k_risk_factors.md` | 4.8 KB | 8 sections | 06-09 |
| D01 | `data/synthetic/meridian_customers.jsonl` | 60 rows | 60 rows | 37-62 (planned) |
| D01 | `data/synthetic/crosswalk.jsonl` | 34 rows | 34 rows | 62 capstone (planned) |
| D02 | `data/synthetic/accounts_transactions.jsonl` | 558 rows | 558 rows (101 accounts, 457 transactions) | 40, 46, 49 (planned) |
| D03 | `data/synthetic/aml_alerts_cases.jsonl` | 30 rows | 30 rows | 46, 51, 56 (planned) |
| D03 | `data/synthetic/aml_watchlist_lookalike.jsonl` | 24 rows | 24 rows | 46, 48 (planned) |
| D04 | `data/synthetic/loan_packets/` | 52 files | 6 packets, 50 packet files | 43 (planned) |
| D05 | `data/synthetic/policy_corpus/` | 28 files | 24 documents, 40 questions | 41, 42 (planned) |
| D06 | `data/synthetic/contact_center_calls/` | 40 files | 36 transcripts | 52, 54, 61 (planned) |
| D07 | `data/synthetic/payments_ops/` | 9 files | 78 payments, 18 disputes, 14 approvers, 5 run logs | 40, 50, 57 (planned) |
| D08 | `data/synthetic/agent_estate_cost.jsonl` | 26 rows | 26 rows | 53-62 (planned), S20 evidence pack |

Every committed data and schema file matches the generator (`python -m fsi_workshop.generate_data --check`).

## Historical live observations (August–September 2026)

These retained observations were recorded by hand for the earlier 36-notebook workshop. They are historical evidence, not current validation of the 62-notebook candidate or the current model lineup.

Reproduce with:

```bash
python -m fsi_workshop.cli preflight --class-size 12
python -m fsi_workshop.cli run-live-smoke
python scripts/run_notebooks.py
python scripts/check_executed.py --require --require-network
```

| Check | Last observed | Result |
| --- | --- | --- |
| Full published notebook path | 2026-09-01 | 36/36 executed cleanly against the reference project |
| Live Sonnet endpoint smoke suite | 2026-09-01 | 4/4 passed after the final dependency install |
| Preflight, class size 1 | 2026-09-01 | 33 PASS, 1 WARN (no Haiku deployment) |
| Preflight, class size 12 on Sonnet | 2026-08-30 | FAIL - 125% of TPM. This is the expected, correct behaviour. |
| Foundry Agent Service path, notebooks 34-36 | 2026-09-01 | Prompt agents, Toolbox MCP, and both hosted-agent containers executed live |
| `07-cache-ordering` probe | 2026-08-30 | Cache hit proven; volatile-first proven to never hit |
| Synthetic data generation (original datasets) | 2026-08-30 | 44 complaints, 24 KYC, 30 fraud alerts |

The class-size-12 failure is not a defect. The reference deployment has 20,000 TPM on Sonnet and a synchronised class of 12 needs roughly 25,000. Preflight is supposed to refuse. If you change it to a warning you have not fixed anything, you have only moved the discovery to the middle of a customer session.

## Validation scope and exclusions

The validation claim excludes the following:

- Catalog modules marked `designed` do not have standalone notebooks and were outside the historical 36-notebook execution claim. A `covered_here` reference means the material is folded into a shipped notebook, not that the standalone roadmap module exists.
- The capability coverage gate proves that claimed core and extension topics are present. It does not prove teaching depth or model quality; the attendee review remains a separate human check.
- Microsoft documents no built-in content filtering for direct Claude model-deployment calls. Hosted-agent guardrails are a separate preview surface. The workshop builds application-layer controls for direct calls.
- Microsoft documents CCU conversion from Anthropic's published model rates. Private-offer discounts, currency conversion and tax are outside the workshop estimate.
- Nothing here has been run against a Hosted-on-Anthropic deployment. Every Anthropic-hosted status in the compatibility matrix comes from documentation, not observation.

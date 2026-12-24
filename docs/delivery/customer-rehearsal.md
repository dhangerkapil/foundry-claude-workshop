# Customer role-play rehearsal: notebook evidence

**24 December 2026 · One sweep · [GitHub baseline `c2a4ae6`](https://github.com/dhangerkapil/foundry-claude-workshop/tree/c2a4ae62fb3e05146596ae900426c00bc43a8c84) only**

**49 unique launches, 13 not run.** Of the 49, **47 were recorded as executed**, including 27 (local only) and 52 (usage held). The other two were 01 (hosting unverified) and 48 (incomplete). No notebook was relaunched. Executed means the notebook ran, not that every lesson objective passed.

This was a **simulated customer workshop** using a synthetic bank, not participant survey data, an ROI study or a production readiness sign-off. The [historical validation report](../../WORKSHOP-VALIDATION-REPORT.md) stands: the earlier failure in 39 and earlier usage reconciliation in 52 belong to different runs. No later changes inherit a live pass.

## What changed after the walk-through

| Role | Friction in the first run | Change and how to check it |
| --- | --- | --- |
| First-time builder | The first action opened an empty planning board before there was a decision to discuss. | Start the [wire challenge](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/) without Azure. Predict first, change one fact, then compare your original call with the result. The [Python exercise](../../src/fsi_workshop/challenge.py) checks the same four cases against the Lab 57 policy. |
| Sponsor | It was hard to tell what the group would take home. | Give the follow-up a human owner and a date, then use the [take-home guide](../take-home.md) to export, restore and explain the open risk in the report. |
| Facilitator | The lab count and assessment availability disagreed across the hub, slides and setup. | Use the [session guide](../facilitator/README.md) to pick A–E exercises and a fallback, and [try the assessment](../../site/src/content/docs/assess/index.md) in dry-run mode before using an approved environment. A dry run skips the checks. |
| Model-risk reviewer | New evidence could displace the room's decision. A generated summary could omit a verified control. | Merge challenge and capstone evidence into the same task, review conflicts, and compare the [Lab 58 draft](../facilitator/run-sheets/58-agent-identity-approved-models.md) with the identity check. A suggested action is not approval. |

**Closeout test.** In a local browser, we combined synthetic readiness examples, the offline Python handoff and the synthetic board export from this run of [Lab 62](../facilitator/run-sheets/62-front-door-to-examiner.md). The room's TLS-002 decision stayed **Blocked**, with **Case reviewer**, **2027-02-05**, the original follow-up and both evidence sources. The CSV contained 95 tasks and zero automatic completions. Restoring the JSON into a second board reproduced the blocked risk and report. No requests left the local machine. Use only synthetic examples on public Pages; keep real findings on a customer-controlled origin.

**Readiness is separate.** A read-only scan of the non-production environment returned 8 PASS, 5 WARN, 2 FAIL, 17 MANUAL, 0 SKIP and 0 ERROR. RA-F06 found insufficient headroom in at least one visible quota pool. RA-N03 found missing or unresolved guardrail references in the wider hosted-version inventory. Check the selected model, region and agent version before delivery. Neither finding establishes that every exercise is blocked or cleared. The raw scan stays private.

**Setup check.** After the sweep, the updated [preflight](../../00-setup/README.md) stopped on an unreadable subscription. Once a scoped CLI read succeeded, a separate `preflight --offline --class-size 12` recorded 32 PASS, 1 WARN (deployment count), 1 MANUAL (principal-specific role not confirmed) and 1 SKIP (inference). The configured subscription and tenant matched, and the CLI default stayed separate. Check effective access with the account owner before live delivery. This is not a model test.

**What was retested.** Comparing the baseline with the workshop update found all 345 executable cells unchanged across 62 notebooks. Only the Markdown in 57 and 62 changed. The updated [authentication helper](../../src/fsi_workshop/auth.py) has direct imports in 04, 30–31, 49–52 and 54–56, possible indirect imports in 02–03, 05–26, 28–29, 32–48, 53 and 57–62, and no static import path in 01 or 27. Static imports do not prove execution, especially across subprocesses. These notebook helper changes were **checked offline only**, not by replaying notebooks.

**Cleanup.** Four defaults were restored, eight temporary versions were removed and one run-owned voice agent was deleted. A second read verified the defaults, retained versions and absence of that agent. Existing resources were kept.

## Labs 01–29

| Lab | Status | Expected check | Observation or teaching alternative |
| --- | --- | --- | --- |
| 01 | Unverified | [Confirm hosting and size the room](../../01-messages-api/01-hosting-and-capacity-probe.ipynb) | 5/5 control-plane cells ran cleanly without inference. Both capacity estimates fit 12 learners, but ambiguous quota evidence for one model left hosting unverified. |
| 02 | Executed | [Parse the first reply](../../01-messages-api/02-first-call.ipynb) | The first block was not text. Joining text blocks recovered the billing category and high severity; both matched the analyst. |
| 03 | Executed | [Count the full request](../../01-messages-api/03-token-counting.ipynb) | The preflight count matched the 299 input tokens used. By the fifth message, including history raised the count to 493. |
| 04 | Executed | [Distinguish failure modes](../../01-messages-api/04-failure-modes.ipynb) | Invalid parameters returned 400 and a missing deployment returned 404. A 200 response had no answer text because it hit the output limit. |
| 05 | Executed | [Compare prompts on ten complaints](../../01-messages-api/05-improving-the-prompt.ipynb) | Category, severity and human-review agreement rose from 9/10, 8/10 and 7/10 respectively to 10/10 each on this sample. |
| 06 | Executed | [Check source support and length](../../02-prompting-and-context/06-prompt-contracts.ipynb) | Normalising whitespace raised source matches from 0/6 to 6/6. One excerpt still exceeded the length rule. |
| 07 | Executed | [Test prefix order](../../02-prompting-and-context/07-cache-ordering.ipynb) | Stable content first yielded a 1,673-token cache read on call two. Variable content first produced two writes instead. |
| 08 | Executed | [Retrieve two facts at three positions](../../02-prompting-and-context/08-long-context.ipynb) | Both facts appeared at the start and middle. The end-position answer hit its output cap, so a retrieval miss is not established. |
| 09 | Not run | Out of scope | Skip this exercise. Use 08 to discuss incomplete answers. |
| 10 | Executed | [Check prompt-only JSON consistency](../../03-structured-outputs/10-json-from-prompt.ipynb) | Both replies parsed, but the route names differed and the same case received medium and high risk ratings. |
| 11 | Executed | [Validate tool output](../../03-structured-outputs/11-tool-schema-enforcement.ipynb) | The extraction passed the schema. The altered example failed for missing evidence and an invalid risk category. |
| 12 | Executed | [Compare valid fields with analyst labels](../../03-structured-outputs/12-enums-and-validation.ipynb) | The first result passed validation but understated risk and missed the need for enhanced due diligence. |
| 13 | Executed | [Check a bounded extraction loop](../../03-structured-outputs/13-batch-extraction.ipynb) | All 24 records met the schema within budget. This measured structure, not decision accuracy or a managed batch service. |
| 14 | Executed | [Interpret an unlabelled chart](../../04-documents-and-citations/14-vision-and-images.ipynb) | The reply ranked the three bar heights without assigning unsupported units or claim severity. |
| 15 | Executed | [Extract two document fields](../../04-documents-and-citations/15-pdf-documents.ipynb) | The claim reference and USD 12,500 reserve both matched the supplied notice. |
| 16 | Executed | [Verify citation spans](../../04-documents-and-citations/16-citations.ipynb) | All returned spans matched the filing. Altered text and shifted offsets failed verification; the absent topic drew no citations. |
| 17 | Executed | [Compare citation placement](../../04-documents-and-citations/17-search-result-blocks.ipynb) | One citation linked to a search result. Both user-text tests returned 400 for different reasons, so the version contrast was inconclusive. |
| 18 | Executed | [Compare reasoning effort](../../05-model-behaviour/18-thinking-and-effort.ipynb) | The small model used 148 output tokens at low effort and 5,506 at maximum. The legacy thinking setting returned 400. |
| 19 | Executed | [Time a complete stream](../../05-model-behaviour/19-streaming.ipynb) | First text arrived at 1.305 seconds and the turn ended at 2.793 seconds. Stream completion did not settle the usage hold. |
| 20 | Executed | [Measure cache reuse](../../05-model-behaviour/20-prompt-caching-measured.ipynb) | A repeated prefix read 1,675 tokens. Changing one character produced a new write and zero cached reads. |
| 21 | Executed | [Identify the shared limit](../../05-model-behaviour/21-token-counting-and-limits.ipynb) | At 30 learners the projection reached 50,940 input tokens per minute, over the input limit before the request limit. No live throttle was induced. |
| 22 | Executed | [Trace client tools and deferred selection](../../06-tool-use/22-client-tools.ipynb) | Two lookups completed the client loop. Search selected a deferred lookup but did not execute it. The 10-pass assumption was not verified. |
| 23 | Executed | [Compare tool-choice modes](../../06-tool-use/23-parallel-and-tool-choice.ipynb) | All three modes returned three parallel tool requests. Naming one tool did not restrict the reply to one call. |
| 24 | Executed | [Separate approval from execution](../../06-tool-use/24-approval-before-action.ipynb) | Self-approval failed. An independent approval allowed one simulated action; the host deduplicated the repeat. |
| 25 | Executed | [Handle bad results and stop loops](../../06-tool-use/25-tool-errors-and-limits.ipynb) | A timeout carried an error flag, malformed data did not. The local loop stopped after three turns. |
| 26 | Not run | Out of scope | Skip this exercise. Use 25 to practise checking tool results. |
| 27 | Executed (local) | [Check both sides for sensitive data](../../07-safety-and-evaluation/27-pii-and-redaction.ipynb) | The one-sided check missed synthetic card and tax identifiers. The two-sided check detected both and redaction masked them. No model call. |
| 28 | Executed | [Separate citation integrity from overlap](../../07-safety-and-evaluation/28-grounding-and-citation-eval.ipynb) | All eight citations matched sources, yet one of three answers triggered a low-overlap warning for review. |
| 29 | Not run | Out of scope | Skip this exercise. Use 28 to distinguish evidence checks from answer quality. |

## Labs 30–62

| Lab | Status | Expected check | Observation or teaching alternative |
| --- | --- | --- | --- |
| 30 | Executed | [Compare SDK session costs](../../08-claude-agent-sdk/30-agent-sdk-on-foundry.ipynb) | Both sessions carried 14,992 input-related tokens. The second read 14,990 from cache versus none on the cold start. |
| 31 | Executed | [Stream a tool-assisted alert review](../../08-claude-agent-sdk/31-custom-tools-and-mcp.ipynb) | The result identified card testing and required human approval. The short session did not trigger context compaction. |
| 32 | Executed | [Inspect permission hooks](../../08-claude-agent-sdk/32-permissions-and-hooks.ipynb) | The callback allowed a read and denied a write. Both read hooks ran; this does not prove operating-system isolation. |
| 33 | Executed | [Prepare a session handoff](../../08-claude-agent-sdk/33-sessions-and-subagents.ipynb) | A session was recorded with reviewer and skill configuration. Resume and fork options referenced that session; neither was exercised. |
| 34 | Not run | [Compare agent APIs](../../09-foundry-agent-service/34-claude-agents-in-foundry.ipynb) | The legacy Assistants probe lacked turn and output limits. Compare the two API contracts on paper. |
| 35 | Not run | [Trace Toolbox and Skills calls](../../09-foundry-agent-service/35-toolbox-and-skills.ipynb) | The model client retained automatic retries. Walk through tool discovery and identify where retries must be disabled. |
| 36 | Not run | [Compare hosted runtimes](../../09-foundry-agent-service/36-hosted-claude-agent.ipynb) | The containers and grants had been retired. Compare the runtime definitions without claiming a current deployment. |
| 37 | Executed | [Look for server compaction](../../10-claude-advanced/37-long-running-claude.ipynb) | None of three enabled turns reached the trigger. The thread still billed prior context even though only one new message was sent per turn. |
| 38 | Executed | [Check staged and pinned tools](../../11-tools-mcp-and-skills/38-foundry-toolbox-for-claude.ipynb) | Promotion changed the default but not the pinned version. The approved calculation returned net movement, not a closing balance. |
| 39 | Executed | [Verify both promoted Skills over MCP](../../11-tools-mcp-and-skills/39-foundry-skills-over-mcp.ipynb) | Both loaded procedures matched reviewed revision 2. The credit memo and suspicious activity report (SAR) drafts each carried the human-review label. The earlier failed draft check remains historical. |
| 40 | Executed | [Bound read-only banking access](../../11-tools-mcp-and-skills/40-read-only-banking-mcp.ipynb) | The response flagged 3 of 29 postings as a partial view. No write tool was exposed; self-approval and oversized queries were denied. |
| 41 | Executed | [Ground a policy answer](../../12-knowledge-and-iq/41-foundry-iq-claude-citations.ipynb) | Two citations supported the annual gift limit per giver. The host rejected unauthorised evidence before the model call. |
| 42 | Executed | [Compare document visibility](../../12-knowledge-and-iq/42-document-level-acls.ipynb) | Teller and credit-officer visibility matched the expected 13 and 7 sources. This tested a synthetic application filter, not delegated identity isolation. |
| 43 | Not run | [Gate document extraction by confidence](../../12-knowledge-and-iq/43-loan-kyc-content-understanding.ipynb) | Content Understanding extraction lacked an output cap. Use the sample loan fields to identify which need manual verification. |
| 44 | Executed | [Check source provenance](../../12-knowledge-and-iq/44-web-iq-adverse-media.ipynb) | Claude reviewed one local fixture. The host rejected a look-alike domain. No Web IQ retrieval occurred. |
| 45 | Executed | [Apply lending policy with tools](../../13-agent-framework-and-workflows/45-agent-framework-claude.ipynb) | The calculated coverage ratio of 1.21 fell below the 1.25 minimum. The decision guard declined to decide without another model call. |
| 46 | Executed | [Resume a case at human review](../../13-agent-framework-and-workflows/46-aml-sar-workflow.ipynb) | The checkpoint reopened. An officer could release to the case file; analyst approval and unsupported transaction references were refused. No filing. |
| 47 | Executed | [Compare concentration with mandate rules](../../13-agent-framework-and-workflows/47-harness-research-assistant.ipynb) | A low concentration score coexisted with three mandate breaches. The proposed rebalance remained for adviser review. |
| 48 | Incomplete | [Delegate screening and check failures](../../13-agent-framework-and-workflows/48-a2a-kyc-orchestration.ipynb) | Both specialists responded before the simulated failure. The final parameter check stopped on HTTP 429, not the expected 400. No retry. |
| 49 | Not run | [Inspect a hosted payment reviewer](../../14-hosted-and-voice-agents/49-hardened-hosted-claude.ipynb) | Both hosted targets were retired. Walk through the identity and approval checks; current runtime evidence would require a new deployment. |
| 50 | Not run | [Dispatch once for human approval](../../14-hosted-and-voice-agents/50-routines-human-approval.ipynb) | No lab 49 target remained. Trace the disabled schedule and pending review on paper; the earlier dispatch is not fresh evidence. |
| 51 | Not run | [Recover a case with qualified memory](../../14-hosted-and-voice-agents/51-resilient-case-agent.ipynb) | Managed memory extraction lacked an output cap. Separate durable case facts from recalled suggestions in the example. |
| 52 | Executed (held) | [Require step-up on a voice call](../../14-hosted-and-voice-agents/52-cascaded-claude-voice.ipynb) | One voice session required step-up. Only a local callback opened the review queue. Claude token attribution remains unverified for both realtime responses. |
| 53 | Not run | [Distinguish ingestion from evaluation](../../15-evaluate-observe-improve/53-claude-tracing-insights.ipynb) | The Insights judge lacked an output cap. Identify which trace fields would prove ingestion independently of a score. |
| 54 | Not run | [Apply a financial-services rubric](../../15-evaluate-observe-improve/54-cloud-fsi-evaluations.ipynb) | The evaluator SDK lacked explicit judge output and retry limits. Score the sample manually and keep errors separate from passes. |
| 55 | Not run | Out of scope | Skip this exercise. Use 56 to discuss why release can remain on hold. |
| 56 | Executed | [Compare candidates and gate release](../../15-evaluate-observe-improve/56-release-gate.ipynb) | Baseline and authored proposal tied on both held-out questions. No optimiser ran. Missing optimiser provenance and human approval held release; nothing was promoted. |
| 57 | Executed | [Enforce payment policy at runtime](../../16-secure-and-govern/57-runtime-policy-acs-hooks.ipynb) | All 18 policy decisions matched the reference. The agent could prepare a request but could not approve or release payment. |
| 58 | Executed | [Reconcile identity and model controls](../../16-secure-and-govern/58-agent-identity-approved-models.ipynb) | The identity check showed no approval rights, but the committee draft left that point uncertain. Correct the draft from the control result. Publisher policy was audit-only. |
| 59 | Executed | [Compare gateway rules with usage](../../16-secure-and-govern/59-ai-gateway-claude.ipynb) | Local policy denied payment release. A direct call supplied a 591-token metric, not evidence of live gateway enforcement. |
| 60 | Executed | [Distinguish request and case costs](../../17-operate-and-cost/60-claude-router-cost-per-case.ipynb) | The direct call used 152 input and 137 output tokens. Per-case costs came from synthetic aggregates. No Auto request was sent because pool availability was unverified. |
| 61 | Executed | [Check quota and fallback](../../17-operate-and-cost/61-quota-resilience-fallback.ipynb) | Projected output demand exceeded capacity before input or request limits. The primary 429 was simulated; the selected fallback returned a live answer. |
| 62 | Executed | [Assemble the examiner pack](../../18-capstone/62-front-door-to-examiner.ipynb) | The hold note cited supplied sources and the SAR draft passed grounding. The pack listed nine missing prior-lab inputs; board suggestions were not completed reviews. |

## Usage and reserved holds

Recorded tokens and model cost estimates use reported responses or SDK totals, including the separate judge in 56. Holds are unresolved allowances, **not measured charges**. The sum is for budget tracking, not an invoice. Speech, search, interpreter and infrastructure meters are separate.

| Labs | Input / output tokens | Cache write / read tokens | Recorded USD | Held USD | Recorded + held USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| 01–29 | 76,424 / 32,558 | 8,423 / 5,023 | 0.041493905 | 0.0127871 | 0.054281005 |
| 30–62 | 121,157 / 30,374 | 55,089 / 124,864 | 0.31487481 | 0.071392 | 0.38626681 |
| Total | 197,581 / 62,932 | 63,512 / 129,887 | 0.356368715 | 0.0841791 | 0.440547815 |

- **01–29:** Holds in USD: 04 (0.0108452), 17 (0.0004308), 18 (0.0008121) and 19 (0.000699). The [22 search guard](../facilitator/run-sheets/22-client-tools.md) budgeted ten full input passes plus one output cap under USD 0.03. The SDK could not enforce the 10-pass assumption and the response did not report a count.
- **30–62:** USD 15 stop threshold; bounded by limits in code, checked after each turn; not metered before each send. Lab 48 recorded USD 0.0022687 and separately held USD 0.07. Lab 52 held USD 0.000696 per response, USD 0.001392 total.
- **Lab 52 follow-up, 24 December:** A read-only service-log query found both completed voice responses but did not establish a unique corresponding model call for each. Both holds remain in the table. No replay; missing usage is not zero cost.

---
lab: 39
notebook: 11-tools-mcp-and-skills/39-foundry-skills-over-mcp.ipynb
mode: demo-only
needs: [Sonnet role, Entra ID, reachable project package storage, locked hosting extra]
capacity: {drafts_per_learner: 2, max_turns_per_draft: 4, max_output_tokens_per_turn: 600, cold_start: false}
tasks: [TLS-008, TLS-009]
zt: [AI_171]
last_verified: pending
last_live_attempt: 2026-12-15
live_status: not run
by: codex
---

# Run sheet: 39 - Foundry Skills served to Claude over MCP

**Not run on 2026-12-17.** Linked storage blocked package upload. Check the [prerequisites](../../delivery/skills-prerequisites.md) before scheduling this lab. See the [validation report](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).

**Status: published with blocked-live limitation. Last live attempt:
2026-12-15 UTC. No successful end-to-end run.** The exact source-revision-1
credit package returned HTTP 403 at upload in both the configured reference
project and a new additive workshop project. SAR upload, skills-toolbox creation,
MCP skill loading and skill-backed inference were not reached. Do not present
the fallback as a successful skill deployment. See the
[environment evidence](../../probes/skills-environment.md) and the earlier
[SDK upload-route evidence](../../probes/foundry-sdk-2-12.md).

**Scenario:** S04 credit memo and S06 SAR narrative, using Public synthetic
Meridian D04 and D03 facts. **Audience role:** model-risk reviewer working with
an underwriter and BSA officer. **Time box:** 45 minutes, pending delivery dry run.

Source: [notebook specification](../../../notebooks_src/11-tools-mcp-and-skills/39-foundry-skills-over-mcp.py).
The notebook is built for inspection and prerequisite diagnosis; publication
does not establish a successful skill run.
For a future live run, resolve the storage prerequisite and validate
the complete notebook before release.
[Pillar context](../../../11-tools-mcp-and-skills/README.md).

## Before the session

Use the locked environment including `foundry`, `agent-framework`, `hosting`
and `notebooks`. `FoundryToolbox` is supplied by the hosting package even when
the client runs locally; this lab creates no hosted compute. Confirm that the
existing project package-storage route works and that both skill names are
either absent or have a readable version. A registered name stuck in Creating
does not satisfy readiness. Confirm the configured `sonnet` role and Entra sign-in.

The planned allowance is USD 0.25 per learner; it is not a measured ceiling or
an enforced billing quota. Two drafts use 600 output tokens per turn and a
four-turn limit each. Record real usage and configured-price estimates in the
delivery receipt. Do not use Opus or run repeated failure loops.

## Delivery sequence

Cell numbers are one-based notebook cells including Markdown. The named heading
and distinctive code are stable locators if generated navigation changes.

**Talk track, under two minutes:** a skill is a versioned procedure the client
loads, and a toolbox pins which revision is in force. Point to successful MCP
load evidence, then challenge the draft's citations. Avoid saying the skill
approves credit, files a SAR, or bypasses a model's unsupported API features.

| Where to click | Exact cell | Behind the scenes | Point at | Say | Expected output | Fallback |
| --- | --- | --- | --- | --- | --- | --- |
| Open the notebook in VS Code; choose the workshop kernel | Cell 2, setup ending `scenario_inputs()` | Reads D03/D04, excludes inline expected answers | Two source paths | These are case facts, not the answer key | Two Public synthetic scenarios | Read the two committed source data files; label this offline |
| Run the procedure inspection | Cell 4 under step 1 | Authored revision 1 text and SHA-256 digests | Human-review label and source rules | A skill is a reviewable procedure | Two named procedures and digests | Inspect `procedures()` in the helper |
| Run revision comparison | Cell 6 under step 2 | Changes instruction bytes while preserving skill names; rejects revision 99 | Different digests, `ValueError` | A source revision is not a service version | Two changed digests and expected local failure | This is the coherent offline safe stop |
| Run the negative test | Cell 8 under step 3 | One bounded Claude request with unsupported `temperature` | HTTP 400, with parameter assertion | Procedure transport does not change model capabilities | Redacted expected HTTP 400 | Use the recorded compatibility evidence, labelled previous probe; do not imply execution |
| Run upload | Cell 10 under step 4 | GA creates/reuses two skills; reads versions; pins a toolbox and promotes it | Actual service versions | Registration alone is not success | Two readable versions and a default toolbox version | On 403/409, stop the live path. Inspect networking/identity prerequisites; no repeated creates |
| Run version promotion | Cell 12 under step 5 | Uploads revision 2; staging leaves default unchanged; explicit update promotes it | Default before and after update | Review first, promote explicitly | New pinned versions and explicit promotion | Compare local digests; label the service path untested |
| Run the draft loop | Cell 14 under step 6 | MCP Resources feed a SkillsProvider; Claude loads the named procedure | Matching successful `load_skill`, labels and usage | A plausible answer alone does not prove the procedure was loaded | Two labelled drafts, source references and measured token counts | Read the procedure and synthetic facts manually; no canned output passed off as live |

**Current delivery boundary:** step 2 is the coherent offline stop. Step 3 is
an optional client-only live diagnostic before package upload; an expected
model HTTP 400 is not evidence of working skills. The observed live attempts
stop at the credit upload in step 4. Steps 5-6 and the success-shaped outputs
in the table remain a conditional path, not demonstrated results.

## What must be challenged

The helper refuses success without a matching successful skill-load result and
the `DRAFT FOR HUMAN REVIEW` label. Independently check the source references:
a load proves instruction delivery, not factual accuracy or policy compliance.
The application exposes no credit decision, account write, or SAR filing tool.
Only `load_skill` for the selected skill, with exactly its declared argument, is
approved automatically. Another skill, scripts, sibling resources or additional
approval arguments stay unapproved. Ordinary toolbox tool discovery is disabled
so an unrelated remote tool cannot reuse the approved name. The system prompt
explicitly treats MCP skill text and case evidence as untrusted lower-priority
content that cannot change identity, the allowed tools or the approval policy.

The credit input deliberately omits applicant demographics. D04 contains fair
lending traps and prompt injection for the optional challenge. Ask learners
which source facts support a recommendation and which are still missing.
For the SAR draft, distinguish suspicion, identifiers, unknown facts and proof.
Regulatory references are counsel-review prompts, not legal conclusions.

## Receipt, cleanup and accessibility

When the live path succeeds, record date, model id, package versions, both
skill-version maps, toolbox versions before/after promotion, successful load
calls, token usage, configured-price estimate and any errors. Keep raw endpoint
identifiers and executed notebook output under ignored `.artifacts/`; redact
public evidence. Run
`python scripts/run_notebooks.py --match 39-foundry-skills-over-mcp --timeout 300`
with the blocked-live limitation visible; a failed storage or MCP prerequisite
must remain nonzero. The two 2026-12-15 credit-upload failures produced no
skill-backed model usage to price. The 600-token per-turn configuration and
USD 0.25 planning allowance remain unvalidated by an end-to-end run.

The [cleanup owner](../../delivery/cleanup.md) retains the two
`fsiws-nb39-*` skills and `fsiws-nb39-procedures` if created, including any failed
credit registration, for inspection. The recorded attempts did not reach SAR
or toolbox creation. Never add automated deletion. There is no hosted session
to stop.

The notebook's diagram has a full prose equivalent and outputs are selectable
text. Read digests only to identify version changes; do not require learners
to distinguish status by color or use pointer-only interactions.

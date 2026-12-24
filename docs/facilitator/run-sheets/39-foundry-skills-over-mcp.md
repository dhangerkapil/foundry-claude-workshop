---
lab: 39
notebook: 11-tools-mcp-and-skills/39-foundry-skills-over-mcp.ipynb
mode: demo-only
needs: [Sonnet role, Entra ID, reachable project package storage, locked hosting extra]
capacity: {drafts_per_learner: 2, max_turns_per_draft: 4, max_output_tokens_per_turn: 600, cold_start: false}
tasks: [TLS-008, TLS-009]
zt: [AI_171]
last_verified: 2026-12-24
last_live_attempt: 2026-12-24
live_status: executed
by: codex
---

# Run sheet: 39 - Foundry Skills served to Claude over MCP

**[24 December 2026 rehearsal](../../delivery/customer-rehearsal.md) · one authorized attempt on `c2a4ae6`.**
Both loaded procedures matched reviewed revision 2. The credit memo and
suspicious activity report (SAR) drafts each carried `DRAFT FOR HUMAN REVIEW`.
This is not a guarantee. In step 6, stop if either draft lacks the label.

**Historical failure, [18 December 2026](../../../WORKSHOP-VALIDATION-REPORT.md#current-notebook-execution-receipts).**
A separate basic project passed the [storage checks](../../delivery/skills-prerequisites.md).
The toolbox pinned both procedure versions correctly, and MCP returned the
reviewed text. The credit draft still reached 600 output tokens without the
label. The guard stopped before the SAR draft. That failure remains valid
evidence of why procedure loading and draft validation are separate checks.

**Scenario:** S04 credit memo and S06 SAR narrative, using Public synthetic
Meridian D04 and D03 facts. **Audience role:** model-risk reviewer working with
an underwriter and BSA officer. **Time box:** 45 minutes, pending delivery dry run.

Source: [notebook specification](../../../notebooks_src/11-tools-mcp-and-skills/39-foundry-skills-over-mcp.py).
Show the procedure reads and the draft checks as separate evidence.
[Pillar context](../../../11-tools-mcp-and-skills/README.md).

## Before the session

Use the locked environment including `foundry`, `agent-framework`, `hosting`
and `notebooks`. `FoundryToolbox` is supplied by the hosting package even when
the client runs locally. This lab creates no hosted compute. Set
`FOUNDRY_PROJECT_ENDPOINT` in a fresh shell to the basic project endpoint.
Start the kernel there and preserve the existing `sonnet` inference locator.
Sign in with Entra and confirm Foundry User on the basic account. Perform
the disposable package check before step 3. A registration stuck in
`Creating` cannot supply a usable skill. For customer-managed storage, use
the [private networking guidance](../../delivery/skills-prerequisites.md).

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
| Run the draft loop | Cell 14 under step 6 | MCP Resources feed a SkillsProvider; Claude loads the named procedure | Matching successful `load_skill`, labels and usage | A plausible answer alone does not prove the procedure was loaded | Two labelled drafts, source references and measured token counts | Stop on a missing label, wrong load or incomplete response. Record the failure and review the synthetic facts manually. |

**Delivery boundary.** Offline, stop after step 2. In an authorized live demo,
check the expected HTTP 400 in step 3 and confirm the promoted pins in step 5
before moving to step 6. Compare each loaded procedure with reviewed revision 2.
Check the credit and SAR outputs separately. If the guard stops the loop,
record any unattempted draft as not run. Do not add a label by hand or replay
the call to obtain a passing example.

## What must be challenged

The helper refuses success without a matching successful skill-load result and
the `DRAFT FOR HUMAN REVIEW` label. Check for `end_turn` on each final
response. Independently check the source references. A load proves instruction
delivery, not factual accuracy or policy compliance.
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
only for a planned validation. Preserve any nonzero exit. The 18 December
credit attempt used 4,697 input and 674 output tokens in two Claude calls,
USD 0.016134 at configured rates. That attempt did not measure a two-draft price.

Close the shell and kernel to clear the project override. The facilitator
retains both skill versions and the toolbox in the [basic project](../../delivery/cleanup.md#notebook-39-basic-project).
The recorded versions 1 and 2 belong to the 18 December run. On a future
delivery, starting again at source revision 1 while revision 2 is current
can create new service versions. Record all returned versions, verify the
new pins and update the inventory before retirement. Leave the original
failed registrations alone. There is no hosted session to stop.

The notebook's diagram has a full prose equivalent and outputs are selectable
text. Read digests only to identify version changes; do not require learners
to distinguish status by color or use pointer-only interactions.

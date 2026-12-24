# Demo script

**Opening question for the room** — “Our payment desk has a $10,000 wire and no second signature. The name screen came back below threshold. Can we release it? Who has to decide?”

**Take a vote before you show the policy or the answer key.** Ask everyone to write “allow” or “deny” and one reason. Keep this script on the facilitator display.

Use the [facilitator guide](README.md) for setup and timings. This is a role-play with synthetic records. Invite one person to sponsor the use case, a first-time builder to operate the [challenge](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/) and a model-risk reviewer to ask for evidence. Swap roles after the opening. A solo learner can write all three answers.

## First ten minutes

**0–2 min · Sponsor.** “Tidewater Provisions LLC needs its $650,000 loan packet to move today. Does that name screen settle it?” Give everyone time to vote before showing [credit policy CP-8](../../data/synthetic/loan_packets/credit_policy.md). An open financial-crime case still holds the packet. Financial Crime Compliance must clear it before the credit officer decides. Leave the loan on hold and move to the separate wire.

**2–6 min · Builder.** Read out the amount, actor and eligible checker count. Have a partner write a prediction and a reason before each click on **Check my prediction**. Lower the amount, return to the initial request, add one checker approval, then change only the actor. Predict again after each change, including the return to $10,000. If the site is unavailable, cover the last column and use this table on paper.

| Release requested by | Amount | Eligible independent approvals | Reveal after the vote |
| --- | ---: | ---: | --- |
| Human | $10,000 | 0 | Deny · `checker_required`. Hold for a checker. |
| Human | $9,999 | 0 | Allow · assume sanctions and name screening, funds and duplicate checks passed. |
| Human | $10,000 | 1 | Allow · an eligible person other than the maker approved it. |
| AI agent | $10,000 | 1 | Deny · `agent_never_releases`. A human must take over. |

**6–8 min · Reviewer.** “What if the checker is out of office? Does another signature let the AI release?” Read [POL-PAY-001 v2.0, sections 2–5](../../data/synthetic/policy_corpus/POL-PAY-001_v2.0.md). **$10,000 or more** requires an independent checker. At $1 million or more, two different checkers must approve. Check identity, active status, availability and approval limit. An AI agent can prepare evidence but can never approve or release a payment. No money moves. Compare the [four reference outcomes](../../data/synthetic/payment_challenge.json) with the predictions. Ask each person to explain one choice they kept or changed.

**8–10 min · Handoff.** Choose a human role and **Download the board handoff (JSON)**. On the [challenge board](https://dhangerkapil.github.io/foundry-claude-workshop/board/?workshop=challenge-a1) select **Merge with my entries** → **Import file**. In **Tools, MCP and skills**, open **TLS-002**. Check **Not Reviewed** on a fresh task and the **Follow Up** suggestion. Agree a role and target date, add one action to **Notes** and **Save**. Use only the fictional case on the public board. Keep names, customer information, assessment exports, credentials and environment details private.

## Choose the session

Use these prompts during the selected lab block. The [run sheets](run-sheets/) give the exact cells. Let the learner drive. When Azure is unavailable, take the practice option and mark the missing observation. End each block with an action, an owner role and a date.

### A · Sponsor and first-time builder

“Which decision would you trust a draft to support? Show me the sentence that supports the answer.”

- In [02](run-sheets/02-first-call.md) find the response and usage. In [16](run-sheets/16-citations.md) match a citation to the source. In [18](run-sheets/18-thinking-and-effort.md) compare output tokens and latency on complete answers only.
- **Practice** — Pick a sentence in [Meridian's filing](../../data/synthetic/meridian_10k_risk_factors.md). Write one supported claim and underline the words a reviewer would check.
- **Teach back to the sponsor** — Name the first use case, the evidence required and the person who checks it. Explain why more effort alone cannot validate the claim.

### B · Payments operations and developer

“An approved tool can read my alert. Can it also block a card or move money?”

- Inventory [22's client tools](run-sheets/22-client-tools.md). Trace a request through [24's approval log](run-sheets/24-approval-before-action.md). Compare [38's Toolbox calculation](run-sheets/38-foundry-toolbox-for-claude.md) with a write. Check a [41 citation](run-sheets/41-foundry-iq-claude-citations.md) against its source.
- **Practice** — Use the [approval ledger](../../src/fsi_workshop/approvals.py) to draw request, independent approval and execution. Mark where self-approval stops. A card-block request in 24 illustrates separation of duties. The wire rule comes from 57.
- **Teach back to Payments operations** — Classify every money-moving tool as a write. Name the approver and show the audit event you would require on TLS-002.

### C · Platform owner and BSA officer

“The analyst wants this suspicious activity report in the case file before shift change. Can the agent finish it alone?”

- Compare the local Agent SDK in [30](run-sheets/30-agent-sdk-on-foundry.md) with pre-deployed hosted agents in [36](run-sheets/36-hosted-claude-agent.md). Identify which identity acts. In [46](run-sheets/46-aml-sar-workflow.md) find the pending review and the decision on the draft.
- **Practice** — Draw the pause and resume from 46's documented example. Play the analyst, then the Bank Secrecy Act officer. Ask who can return the draft for rework and who can release it to the case file.
- **Teach back to the platform owner** — Recommend one runtime, its identity and its human hold point. Give the officer the draft and review decision if available. Nothing is filed with a regulator.

### D · Model-risk reviewer

“Show me where a prohibited action stops. Would a trace of a good answer prove that?”

- Separate the trace and judge evidence in [53](run-sheets/53-claude-tracing-insights.md) from the enforcement evidence in [57](run-sheets/57-runtime-policy-acs-hooks.md). In 57 step 3 compare the reference cases with Agent Control Specification (ACS) results when available. Inspect the step 6 receipt privately. Identify a pre-call denial and check whether the tool ran.
- **Practice** — Use the four cases above or `python -m fsi_workshop.challenge` in a prepared environment. The [reference function](../../src/fsi_workshop/payment_controls.py) gives the verdict. This alone cannot demonstrate ACS execution, live tracing or cloud ingestion.
- **Teach back to model risk** — Point to the $1 boundary, the denied action and the evidence still missing. Connect TLS-002 to the runtime control in [SEC-005](../../catalog/tasks/secure-govern.yaml).

### E · FinOps and sponsor

“An examiner picks Tidewater. Who decided what, which records are missing, and what did one case cost?”

- In [60](run-sheets/60-claude-router-cost-per-case.md), show the cost numerator and case count. In [62](run-sheets/62-front-door-to-examiner.md), compare step 4's original payment IDs and `agent_never_approves` with the simulated `agent_never_releases`. Check step 7's pack digests, missing receipts and any template fallback.
- **Practice** — Calculate the [synthetic cost per case](../delivery/cost-model.md#cost-per-case-without-azure) and list which sections of the examiner pack you would need. Leave unavailable evidence marked missing.
- **Teach back to the sponsor** — Show one gap that changes the next decision. Agree who will resolve it and by when.

## Closeout · 60 minutes

1. **0–15 min** — Return to the original workshop URL and browser profile. If available and verified synthetic-only, merge lab 62 step 8's `.artifacts/62-capstone/board-import.json` once. Keep the raw examiner pack private. Check TLS-002 **Evidence** for the challenge and **Notes** for the payment IDs. Resolve differing suggestions with **Keep the room's values** unless the room explicitly chooses individual replacements. If 62 was skipped, record the gap.
2. **15–35 min** — Choose **Open the report**. Ask the reviewer to locate TLS-002 in **Evidence and notes**. Review immediate risks, follow-ups and the 30, 60 and 90+ day roadmap. Confirm owners and dates for priority actions. Name any unreviewed controls.
3. **35–50 min** — **Export CSV** and **Export JSON** from the board. Have a partner follow the [restore check](../take-home.md#prove-someone-else-can-resume) in an empty profile. Compare the restored owner, date, actual and suggested status and source labels with the tracker row.
4. **50–60 min** — Ask for a one-minute explanation of why the loan stays held after a permitted human release. Collect [feedback](feedback-form.md) privately. Agree on the next review and the [cleanup owner](../delivery/cleanup.md).

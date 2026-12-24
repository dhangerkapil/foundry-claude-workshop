# Take-home guide

A human asks to release a $10,000 wire with no checker approval. Would you allow it or deny it? Write down your prediction and one reason before looking up the rule. In ten minutes, give a colleague enough evidence to check your reasoning.

## Try the payment desk without Azure

1. Open the [payment release challenge](https://dhangerkapil.github.io/foundry-claude-workshop/challenge/). At Meridian, a fictional bank, a human requests release of Tidewater's $10,000 wire. Assume screening, funds and duplicate checks passed. With zero eligible checker approvals, predict **Allowed** or **Denied** and choose **Check my prediction**.
2. Read the reason. Lower only the amount to $9,999. Predict again and explain what changed.
3. Return to $10,000 with zero checkers. Check that prediction again to unlock the next change. Add one eligible independent human checker approval. Then keep the approval and switch the requester to an AI agent. Explain each decision before opening the [four outcomes](../data/synthetic/payment_challenge.json).
4. Pick a human role and choose **Download the board handoff (JSON)** after exploring all four cases. This simulation makes no payment. The handoff includes your browser predictions. Keep it private.

**Prefer Python or working offline?** In a prepared workshop environment, run `python -m fsi_workshop.challenge` from the repository root. Choose a change, predict each outcome and select an owner. The [Python exercise](../src/fsi_workshop/challenge.py) checks the fixture against lab 57's reference function and writes `.artifacts/payment-challenge/board-import.json`. A later run replaces that file. With only a printed copy, record amount, actor, checker count, prediction and reason on paper, then compare with [POL-PAY-001 v2.0, sections 2–5](../data/synthetic/policy_corpus/POL-PAY-001_v2.0.md).

**After the vote, switch desks.** Does the payment outcome clear Tidewater Provisions LLC's separate $650,000 loan packet? Its name screen fell below the alert threshold, but an open financial-crime case still holds the packet under [CP-8](../data/synthetic/loan_packets/credit_policy.md). Financial Crime Compliance must clear that hold before a credit officer can decide.

## Turn the decision into a task

**Keep the public board synthetic.** Use fictional roles and dates. Never enter real names, customer data, environment details, logs, secrets or actual assessment exports. Sites on the same GitHub Pages origin can read the same browser storage. For engagement records, use an approved private instance on a dedicated origin and keep exports in controlled storage.

1. Open the [challenge board](https://dhangerkapil.github.io/foundry-claude-workshop/board/?workshop=challenge-a1). Keep **Merge with my entries**, choose **Import file** and select **one** challenge handoff. Under **Tools, MCP and skills**, open [TLS-002](../catalog/tasks/tools-mcp-skills.yaml). A fresh card stays **Not Reviewed**. **Follow Up** is a suggestion. Verify `checker_required` and `agent_never_releases` in **Evidence**.
2. Set **Owner** to a human role, confirm a **Target date**, and add a checkable action to **Notes**. For example, “Payments control owner will verify the checker roster and show a denied release before the next review.” Choose **Save**. The room decides status. A prediction never approves a control.
3. In [lab 57](../16-secure-and-govern/57-runtime-policy-acs-hooks.ipynb), compare the reference verdicts in step 3 with the policy engine only if it ran. Inspect the step 6 receipt at `.artifacts/57-runtime-policy/receipt.json` privately. Can you show where a denied request stopped before the tool ran? Mark a skipped engine or missing receipt explicitly.
4. In [capstone 62](../18-capstone/62-front-door-to-examiner.ipynb), step 4 replays three original payments. Compare an agent's **approval** denial (`agent_never_approves`) with the **release** denial on the modified wire. Inspect step 7's digests and missing evidence privately. If step 8 produced a verified synthetic-only `.artifacts/62-capstone/board-import.json`, merge it once into the same board. Keep the examiner pack and raw receipts off the board. If unavailable, record “62 evidence missing” and continue with the challenge alone.
5. Reopen TLS-002. Look for the challenge in **Evidence** and, after the second import, payment IDs in **Notes**. Choose **Keep the room's values** for conflicts unless the group agrees to **Replace ticked fields**. Check the owner, date, status and suggestion again. If the file was rejected, export a backup, read the named field limit and shorten your own notes only if the evidence will still fit.

## Prove someone else can resume

- Choose **Open the report** from the board. In **Evidence and notes**, find TLS-002 and check the sources, decision, owner and date. Review **Follow-ups** and the roadmap with the sponsor.
- Back on the board, **Export CSV** for the tracker and **Export JSON** for recovery. Check the TLS-002 row in the CSV, including its status, suggested status, notes and evidence. Keep the JSON from the **board**, which includes your edits. The challenge handoff alone cannot restore them.
- In a fresh browser profile with storage enabled, open the same board URL. Confirm it is empty. Use **Merge with my entries** and **Import file** with the exported board JSON. Compare the restored card and report with the CSV. Do this before leaving a shared device. **Clear all data** affects every workshop saved on that origin in that profile. Use it only for your own isolated session after verifying the backup.

**Teach it back.** Explain why one dollar changes the checker requirement, why a checker cannot give an AI authority to release, and who can clear CP-8. Have your partner find the supporting rule and the next review date without your help.

## Pick your next session

The [lab index](https://dhangerkapil.github.io/foundry-claude-workshop/labs/) covers 62 notebooks (01–62). Choose a route from the [workshop guide](https://dhangerkapil.github.io/foundry-claude-workshop/guide/). Read the notebook prerequisites first. For a no-Azure session, work the prompts against the linked sources and label results as practice.

| Session and labs | Try this | Bring to the next review |
| --- | --- | --- |
| A · [02](../01-messages-api/02-first-call.ipynb), [16](../04-documents-and-citations/16-citations.ipynb), [18](../05-model-behaviour/18-thinking-and-effort.ipynb) | Match a cited claim to a [filing passage](../data/synthetic/meridian_10k_risk_factors.md). Which output needs human review even if the model used more effort? | One use case, supporting passage and reviewer for the sponsor. |
| B · [22](../06-tool-use/22-client-tools.ipynb), [24](../06-tool-use/24-approval-before-action.ipynb), [38](../11-tools-mcp-and-skills/38-foundry-toolbox-for-claude.ipynb), [41](../12-knowledge-and-iq/41-foundry-iq-claude-citations.ipynb) | Classify each tool as a read or a write. Trace the [approval ledger](../src/fsi_workshop/approvals.py) from request to independent approval. | Tool list, approval evidence and policy citation for Payments operations. Name the approver for every money-moving write. |
| C · [30](../08-claude-agent-sdk/30-agent-sdk-on-foundry.ipynb), [36](../09-foundry-agent-service/36-hosted-claude-agent.ipynb), [46](../13-agent-framework-and-workflows/46-aml-sar-workflow.ipynb) | Compare local and hosted identities. Show where the suspicious activity report (SAR) draft waits for a human. | Runtime choice, identity and review decision for the platform owner and Bank Secrecy Act (BSA) officer. Release to a case file is separate from filing. |
| D · [53](../15-evaluate-observe-improve/53-claude-tracing-insights.ipynb), [57](../16-secure-and-govern/57-runtime-policy-acs-hooks.ipynb) | Which trace shows the model's work? Which rule stops the tool? Compare the two amounts with the [reference code](../src/fsi_workshop/payment_controls.py). | Trace availability, denied call and any missing checks for model risk. |
| E · [60](../17-operate-and-cost/60-claude-router-cost-per-case.ipynb), [62](../18-capstone/62-front-door-to-examiner.ipynb) | Calculate [cost per case](delivery/cost-model.md) and pick one gap in the examiner pack. | Cost basis, evidence gap and restored action plan for the sponsor. |

## Prepare for a live lab

From a new checkout, follow [Lab 00](../00-setup/README.md) for prerequisites and the [mirror fallback](../requirements/README.md) if needed. The local install from the repository root uses Python 3.13 and uv.

```sh
uv sync --locked --python 3.13 --all-extras
python -S scripts/check_pth.py --venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash. Select that environment as the notebook kernel. To see the readiness format without network calls, use `fsi-workshop assess --dry-run --json-out readiness-practice.json` with an unused filename. All checks skip. This tells you nothing about an Azure environment.

For live work use an authorized non-production scope, Entra ID and the [private setup checks](facilitator/README.md#private-setup-checks). Verify the required deployments, hosting, budget and permissions. Lab 36 needs hosted agents prepared in advance. Full preflight can incur a model charge. If access or capacity is missing, stay on the practice route. Check [dated execution evidence](../WORKSHOP-VALIDATION-REPORT.md) and [compatibility](compatibility.md) before relying on a capability.

## Make a decision in 30 days

- **Week 1** — Pick one synthetic case, a measurable outcome, a human decision and a stop condition.
- **Week 2** — Build the smallest read or draft workflow. Document what the model may request, who approves a write and how you will account for cost.
- **Week 3** — Ask an independent reviewer to compare outputs with sources. Record errors, missing evidence, latency and cost per case. Use the [evaluation guide](13-evaluate-observe-improve.md).
- **By day 30** — Decide whether to continue, revise or stop. Assign outstanding privacy, fairness, monitoring, incident response, audit and model-risk reviews. Follow [data handling](governance/data-handling.md) and [cleanup](delivery/cleanup.md). A workshop result grants no production approval.

Leave [feedback](facilitator/feedback-form.md) about one decision you can now explain and one step that still needs work.

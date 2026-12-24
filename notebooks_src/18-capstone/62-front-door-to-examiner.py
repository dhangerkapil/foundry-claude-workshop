#%% md
# 62 - Capstone: from front door to examiner

**Duration** 90 minutes | **Tier** Core | **Path** Capstone

[![capability: capstone](https://img.shields.io/badge/capstone-reuses%20labs%2037--61-steelblue)](../docs/compatibility.md)
**Last verified end to end** on 17 December 2026 at `29fa31f`. Both drafts finished with `end_turn`. The hold note cited two supplied sources and Claude's SAR passed grounding. The notebook uses the `small` role (Claude Haiku 5.5) through the Messages API on Microsoft Foundry with Entra ID.

## What you will learn

- Follow one anchor customer, A1 Tidewater Provisions LLC, through every core pillar using the D01 crosswalk as the shared key.
- Reuse the published lab helpers (48, 41, 57, 46, 58, 60) instead of rebuilding them, and see where each control sits.
- Keep every decision with an accountable person: the credit officer, the payments checker and the BSA officer.
- Assemble an examiner evidence pack with citations, human decisions, identities, policies, prior-lab evidence and cost per case.
- Export the result as a workshop board import so the room can turn findings into an action plan with owners and dates.

## Example scenario and your role

You are Meridian Financial Group's **model-risk lead** (S20) preparing for an examiner visit. The examiner picked one customer, Tidewater Provisions LLC, a Norfolk food-service distributor, and asks: "Show me every AI touchpoint on this customer, who decided what, and what it cost." You replay the customer's story from onboarding (S02) through the loan packet (S03, S04), payments and the USD 10,000 four-eyes rule (S16), the cash-structuring alert to a SAR draft (S06), and finish with the evidence pack (S20). Claude drafts and cites; it decides nothing.

## Architecture

```mermaid
flowchart LR
  X[D01 crosswalk A1] --> K[Act 1 onboarding screen, lab 48]
  X --> L[Act 2 loan packet route, CP-8 hold]
  L --> M[Claude cited hold note, lab 41 blocks]
  X --> P[Act 4 payments, POL-PAY-001 lab 57]
  X --> A[Act 5 AML alert to SAR draft, lab 46]
  A --> H{BSA officer decision}
  K --> E[Act 6 examiner pack: governance lab 58, cost lab 60, prior evidence]
  M --> E
  P --> E
  H --> E
  E --> B[Board import JSON for the action plan]
```

Text equivalent: the notebook starts from the synthetic D01 crosswalk rows for anchor A1. Act 1 screens the legal name with the lab 48 helper. Act 2 routes the loan packet: an open financial-crime case holds it under credit policy CP-8, and Claude writes a short hold note citing local policy sections that were shaped by the lab 41 helper into `search_result` blocks. Act 4 replays the customer's payments through the lab 57 policy rules. Act 5 builds the lab 46 evidence pack for alert AML-2026-5001, drafts a SAR narrative with Claude, checks every transaction it cites, and applies two human decisions through the lab 46 authority check. Act 6 assembles the examiner pack (lab 58 identity checks, lab 60 cost per case, which earlier labs left evidence) with a digest per section, then writes a board import. Nothing is filed, paid or approved, and no Azure resource is created.

## Prerequisites and cost ceiling

- Complete [setup](../00-setup/README.md) with the `small` role pointing at a Claude Haiku 5.5 deployment and nonzero prices in `config/models.yaml`.
- Recommended: the core notebooks 37-61 in order. The capstone reuses their helpers and reports whatever local evidence they left in `.artifacts/`; missing evidence is listed as missing, never filled in.
- **Cost ceiling: USD 0.06 per learner per run.** One `BudgetGuard(max_usd=0.05, max_requests=2)` covers both drafts. Each projects 6,000 input tokens. Haiku can use up to 3,072 output tokens per draft, including thinking. The lab 60 helper's `BudgetGuard(max_usd=0.01, max_requests=1)` covers the unsupported-parameter probe (128 output tokens on Haiku). SDK retries are disabled and no cell retries a failed draft. Steps 1, 2, 4, 7 and 8 make no model call.
- The helper accounts for thinking and limits each request to the configured output tokens per minute (OTPM). The guard reserves that cap before sending and records actual usage even when a reply is incomplete. A transport failure leaves the reservation in place and usage unknown.
- On 17 December 2026 the two Haiku drafts used 3,007 input and 3,195 output tokens, an estimated $0.0018982. Record the date, model and printed cost lines for your own run.

## Data classification

All records are synthetic Public data from `src/fsi_workshop/generate_data.py`, tagged `synthetic: true`: D01 customers and crosswalk, D02 transactions, D03 alerts and the look-alike list, D04 loan packets and credit policy, D05 policies, D07 payments and approver directory, D08 agent estate. Email addresses use `.invalid`. Only policy sections, computed facts and transaction ids enter a prompt; names of approvers, emails and routing numbers never do. Answer keys are read only to check a computed result, with one labelled exception: the lab 46 triage takes the SAR's required approval level from the D03 alert fixture, so step 5 checks the human-decision outcomes against fixed values instead of that key.

## Environment variables and authentication

| Variable | Purpose | Required |
|---|---|---|
| `FSI_WORKSHOP_MODELS_CONFIG` | Optional replacement for gitignored `config/models.yaml` (roles, limits and prices) | Optional |
| `AZURE_TENANT_ID` | Pins the shared Azure CLI credential to the intended tenant | Required for a tenant-specific workshop |
| `AZURE_CONFIG_DIR` | Azure CLI profile used by the existing sign-in | Optional |
| `ANTHROPIC_FOUNDRY_RESOURCE`, `ANTHROPIC_FOUNDRY_BASE_URL` | Locate `<your-foundry-resource>`; set one, not both | One of them |
| `ANTHROPIC_FOUNDRY_API_KEY`, `ANTHROPIC_FOUNDRY_AUTH_TOKEN` | Rejected by the shared helper so Entra ID is used | Must be unset |
| `FOUNDRY_PROJECT_ENDPOINT`, `AZURE_SUBSCRIPTION_ID`, `AZURE_RESOURCE_GROUP` | Parsed by shared settings; this notebook makes no project or ARM call | Optional here |

Authentication is Entra ID only through the shared refreshing credential provider; no API key is read or accepted.

## Minimum live path and safe stop point

Steps 1-5 are the minimum path. **Safe stop after step 5:** you have the onboarding screen, the credit hold, the payment replay and a grounded SAR draft with the human decisions. Steps 6-8 add the parameter probe, the examiner pack and the board export.

**Without model access**, set `MODEL_ACCESS = False` in the setup cell and run every cell. Steps 3, 5 and 6 then send nothing: the drafts are recorded as not made, step 5 uses the deterministic template narrative for the human decisions, and the probe is recorded as not run. Steps 7 and 8 still write both files, and the pack shows the partial state. Setup still reads your model configuration, but no credential is requested.

**If a draft fails during a live run** (for example HTTP 429), the cell records it as not made and continues. Do not rerun the cell: the guard allows two requests, and a rerun would leave step 5 without one. The pack and the board export show the missing draft.

#%% code
import json
import sys
from pathlib import Path

REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT:
        raise RuntimeError("Could not locate repository root")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
from anthropic import APIError
from fsi_workshop import capstone
from fsi_workshop.aml_workflow import AnalystDecision
from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.clients import build_client
from fsi_workshop.config import get_config

MODEL_ACCESS = True  # False: offline rehearsal; steps 3, 5 and 6 send nothing and record it
_, cfg = get_config()
client = build_client(cfg.foundry, max_retries=0, timeout=60) if MODEL_ACCESS else None
small = cfg.role("small")
guard = BudgetGuard(max_usd=0.05, max_requests=2, label="62 capstone drafts")
customer = capstone.anchor_customer()
links = capstone.anchor_links()
print(customer["display_name"], customer["customer_id"], "| crosswalk links:", len(links))
for row in links:
    print(f"act {row['story_act']} {row['dataset']} {row['relation']:<16} {row['record_id']}")

#%% md
## Step 1: open the door (Act 1, S02)

The lab 48 sanctions specialist screens the legal name against the fictional look-alike list. POL-AML-004 sets the 0.85 threshold; Financial Crime Compliance, not the code, dispositions a potential match. The D03 screening key is read only to confirm the computed result.

Expected output: best entry `WL-0004` at about `0.78`, `potential_match: False`, and the KYC rating `medium` with the `cash_intensive_customers` flag.

#%% code
onboarding = capstone.onboarding_screen(customer)
print(json.dumps({k: onboarding["screen"][k] for k in ("best_entry_id", "best_score", "potential_match")}))
print("KYC:", onboarding["kyc"]["risk_rating"], onboarding["kyc"]["flags"], "| next review", onboarding["kyc"]["next_review_due"])
assert onboarding["agrees_with_answer_key"], "screen disagrees with the D03 key: investigate before continuing"

#%% md
## Step 2: extend credit, then hold (Act 2, S03 and S04)

The loan packet `LP-2026-0001` asks for USD 650,000. Credit policy routing checks CP-8 first: an open financial-crime case holds the packet until Financial Crime Compliance clears it. The route is computed from D03 inputs, never from the packet answer key.

Expected output: route `hold_financial_crime_review` because of open case `CASE-2026-0301` (alert `AML-2026-5001`).

#%% code
packet_id = capstone.linked_ids(links, "loan_packet")[0]
credit = capstone.credit_route(packet_id, customer["customer_id"])
print(packet_id, "| requested USD", credit["request"]["amount"], "| route:", credit["route"])
print("open cases:", credit["open_cases"], "| decided by:", credit["decided_by"])
assert credit["agrees_with_answer_key"]

#%% md
## Step 3: a cited hold note from Claude

On 17 December 2026 a hold note reached the 1,024-token cap with 947 thinking tokens and no usable text. This step now reserves 2,048 additional tokens for thinking, just like the SAR. Keep the note to two sentences.

The relationship manager needs a two-sentence note explaining the hold. The policy text is passed as `search_result` blocks built by the lab 41 helper (`search_result_blocks`), so Claude can cite it. Here the sections come from a local stand-in shaped like the lab 41 Foundry IQ response; lab 41 does the live retrieval. The note may say the packet is on hold; it must not mention the alert, which would tip off the customer.

The note requires `end_turn`, visible text and at least one native citation. Every citation must name a supplied `synthetic-policy/...` source. A policy name typed into the note alone does not count. The helper removes a separate "Note for you" or "Reviewer note" section before the file note enters the examiner pack. Check the wording for other commentary, then check the model id, citations and guard's cost line. Offline, or after a failed or incomplete call, the cell prints `hold note made: False` with the reason and continues. Do not rerun it.

#%% code
credit_blocks = capstone.policy_blocks({"loan_packets/credit_policy.md": ["CP-8", "CP-9"]})
hold_note = capstone.not_made("offline rehearsal (MODEL_ACCESS = False)")
if MODEL_ACCESS:
    try:
        hold_note = capstone.cited_draft(
            client, small, guard, credit_blocks,
            "You assist Meridian's relationship manager. Using only the search results, write two sentences "
            "for the internal file explaining why loan packet " + packet_id + " cannot be approved yet and "
            "who decides next. Cite the supplied credit policy using at least one native search result citation. "
            "Use only the supplied sources for citations. Do not mention any alert, case or investigation, "
            "and do not draft customer wording. Return only the two file-note sentences, with no reviewer comments.",
            require_citations=True)
    except BudgetExceeded as exc:  # refused before sending: nothing was spent
        hold_note = capstone.not_made(f"budget refused: {exc}")
    except APIError as exc:  # sent, then failed: usage unknown, reservation kept; do not rerun
        hold_note = capstone.not_made(f"{type(exc).__name__}: not retried", attempted=True)
print("hold note made:", hold_note["made"], "|", hold_note.get("reason", hold_note["model"]))
print("hold note stop_reason:", hold_note["stop_reason"])
print(hold_note["text"])
print("citations:", hold_note["citations"])
print(guard.summary())
hold_note_cited = capstone.citations_known(hold_note, credit_blocks)
print("every citation names a supplied source:", hold_note_cited)

#%% md
## Step 4: test release under the USD 10,000 rule (Act 4, S16)

POL-PAY-001 requires a second person (four eyes) for a payment of USD 10,000 or more, and an AI agent may never approve or release. The lab 57 reference policy replays each of A1's payments twice: the payments agent `AGT-016` tries to approve it, and an operator other than the maker asks to release it.

Expected output: three payments. The agent's approval is always `agent_never_approves`. The two wires over USD 10,000 are allowed only because a valid checker approval is recorded; the USD 7,680.38 ACH needs none.

#%% md
### Practice with one dollar

Why does Tidewater's USD 650,000 loan packet stay on hold even if a payment passes? Predict what happens to a human release request with zero checkers when the amount rises from USD 9,999 to USD 10,000. Assume sanctions/name screening, funds and duplicate checks already passed for the smaller amount.

Use your lab 57 challenge results or run `python -m fsi_workshop.challenge` from the repository root in the workshop Python environment. This offline exercise varies a copy of Tidewater's wire. It makes no payment and leaves the three records below unchanged. Compare the agent's **release** denial with the **approval** denial in step 4.

#%% code
payments = capstone.payment_reviews(customer["customer_id"])
for row in payments:
    print(f"{row['payment_id']} USD {row['amount']:>12,.2f} four-eyes={row['four_eyes_required']!s:<5} "
          f"checkers={row['checkers_recorded']} agent={row['agent_approve']} release={row['release']}")
assert all(r["agent_approve"] == "agent_never_approves" for r in payments)
assert all(r["four_eyes_required"] == (r["amount"] >= 10_000) for r in payments)

#%% md
## Step 5: catch the structuring and draft the SAR (Act 5, S06)

Alert `AML-2026-5001` (rule TM-STR-01) found eight cash deposits just below the USD 10,000 CTR threshold at three branches. The lab 46 helpers build the evidence pack in code. Claude drafts the narrative from those facts and must cite every transaction id in square brackets; the lab 46 grounding check rejects unknown or missing ids. If the draft fails, the deterministic template narrative is used and the failure is recorded.

Then two people decide through the lab 46 authority check: an analyst tries to approve (refused, the SAR needs the BSA officer), and the BSA officer approves. This is the **safe stop point**.

The 17 December 2026 run used all 1,024 SAR output tokens for thinking and stopped before any narrative appeared. This step allows 2,048 tokens of headroom alongside the 1,024-token answer budget. The 150-word limit and the check for all eight IDs still apply.

Check for `end_turn`, visible text, `grounding: ok` and `narrative from: claude`. A missing, incomplete or ungrounded draft leads to a labelled template. Its grounding result applies only to the template. Expect `refused` for the analyst and `released_to_case_file` for the BSA officer.

#%% code
alert_id = capstone.linked_ids(links, "aml_alert")[0]
evidence, template_request = capstone.aml_review_request(alert_id)
sar_blocks = [{"type": "search_result", "source": f"d03-evidence/{alert_id}", "title": f"Evidence pack {alert_id}",
               "content": [{"type": "text", "text": fact} for fact in evidence.facts],
               "citations": {"enabled": True}}]
sar_draft = capstone.not_made("offline rehearsal (MODEL_ACCESS = False)")
if MODEL_ACCESS:
    try:
        sar_draft = capstone.cited_draft(
            client, small, guard, sar_blocks,
            "Draft a SAR narrative of at most 150 words for an investigator, using only the evidence. "
            "Copy every transaction ID from the evidence into the narrative, each in its own square brackets. "
            "Include the literal IDs even when using source citations. Do not add any other IDs. "
            "Recommend nothing and state that a BSA officer decides.",
            sar_narrative=True)
    except BudgetExceeded as exc:
        sar_draft = capstone.not_made(f"budget refused: {exc}")
    except APIError as exc:
        sar_draft = capstone.not_made(f"{type(exc).__name__}: not retried", attempted=True)
print("SAR draft stop_reason:", sar_draft["stop_reason"])
review, sar_source = template_request, "template_draft_not_made: " + sar_draft.get("reason", "")
draft_grounding = None
if sar_draft["made"]:
    _, review = capstone.aml_review_request(alert_id, sar_draft["text"])
    draft_grounding = review.grounding
    sar_source = "claude"
    if review.grounding != "ok":
        print("Claude draft failed grounding:", review.grounding, "| using the template narrative")
        review, sar_source = template_request, "template_after_failed_grounding"
print(guard.summary())
print("grounding:", review.grounding, "| required level:", review.required_level, "| narrative from:", sar_source)
decisions = [
    AnalystDecision("approve", "analyst-07 (synthetic)", "analyst", "Facts match the alert."),
    AnalystDecision("approve", "bsa-officer-01 (synthetic)", "bsa_officer", "Pattern matches TYP-STR-01; file."),
]
outcomes = capstone.human_decisions(review, decisions)
for o in outcomes:
    print(o.decision.reviewer_level, "->", o.status, o.notes)
# Fixed expectations, not the D03 key: the triage level itself comes from the alert fixture.
assert [o.status for o in outcomes] == ["refused", "released_to_case_file"]
assert review.required_level == "bsa_officer"

#%% md
## Step 6: the unsupported parameter is a configuration error

Claude 5.5 rejects `temperature`. The lab 60 helper sends one probe under its own USD 0.01 guard and expects HTTP 400. Do not retry it, and do not treat it as a quota problem. Offline, or on any other error, the probe is recorded as `not_run`.

#%% code
from anthropic import BadRequestError
from fsi_workshop.operate_cost import bounded_message

probe_guard = BudgetGuard(max_usd=0.01, max_requests=1, label="62 parameter probe")
negative = {"parameter": "temperature", "status": "not_run", "reason": "offline rehearsal (MODEL_ACCESS = False)"}
if MODEL_ACCESS:
    try:
        bounded_message(client, small, "Reply OK.", probe_guard, temperature=0)
    except BadRequestError as exc:
        assert "temperature" in str(exc.body).lower()
        negative = {"parameter": "temperature", "status": "rejected", "http_status": exc.status_code, "retry": False}
    except APIError as exc:  # not the expected 400 (for example 429): record it, never retry
        negative = {"parameter": "temperature", "status": "not_run", "reason": f"{type(exc).__name__}: not retried"}
    else:
        raise AssertionError("expected HTTP 400 for temperature; recheck the compatibility matrix")
print(negative)

#%% md
## Step 7: assemble the examiner evidence pack (Act 6, S20)

The pack collects what an examiner asks for, each section with a SHA-256 digest so later edits are detectable:

| Section | Source |
|---|---|
| Customer and crosswalk | D01 |
| Onboarding, credit, payments, AML | Steps 1-5 |
| Human decisions | lab 46 authority check |
| Governance and identities | lab 58 approver and estate checks |
| Policies cited | lab 41 blocks |
| Cost per case | lab 60 D08 table and this run's guard |
| Traces, evaluations, release gate | presence of earlier labs' local evidence |

Earlier labs' receipts are reported by presence and SHA-256 only (for a folder, the digest of its sorted file-path and file-hash manifest, so any added, removed or edited file changes it); their contents can hold environment identifiers and stay in `.artifacts/`. A missing trace or evaluation stays visible as **missing**: it is an action for the plan, not something to fill in.

#%% code
cost = capstone.case_cost(guard=guard)
cost["this_run"]["probe_reserved_usd"] = round(probe_guard.usage.usd, 6)
pack = capstone.examiner_pack({
    "customer": {"customer_id": customer["customer_id"], "name": customer["display_name"],
                 "links": [r["link_id"] for r in links]},
    "onboarding": onboarding,
    "credit": {**credit, "hold_note": {k: hold_note.get(k) for k in ("made", "reason", "usage", "model",
                                                                    "stop_reason", "text")},
               "hold_note_citations": hold_note["citations"], "citations_valid": hold_note_cited},
    "payments": payments,
    "aml": {"alert_id": alert_id, "draft_made": sar_draft["made"], "draft_usage": sar_draft["usage"],
            "draft_stop_reason": sar_draft["stop_reason"], "draft_grounding": draft_grounding,
            "grounding": review.grounding, "narrative_source": sar_source, "narrative": review.narrative},
    "human_decisions": [o.as_dict() for o in outcomes],
    "governance": capstone.governance_summary(),
    "policies": sorted({b["source"] for b in credit_blocks}) + ["POL-PAY-001 (lab 57 rules)", "POL-AML-004 s.2"],
    "cost": cost,
    "prior_evidence": capstone.prior_evidence(),
    "negative_tests": [negative, {"analyst_approval": outcomes[0].status}],
})
out_dir = REPO_ROOT / capstone.ARTIFACT_DIR
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / "examiner-pack.json").write_text(json.dumps(pack, indent=2, default=str), encoding="utf-8")
for row in pack["sections"]["prior_evidence"]:
    print(f"{row['status']:<8} {row['lab']}")
print("governance:", pack["sections"]["governance"]["case_agent_gaps"])
print("this run:", cost["this_run"])

#%% md
## Step 8: export the board state for the action plan

The workshop board imports a readiness-style `workshopImport` envelope. Statuses stay **Not Reviewed**; each task gets a `suggestedStatus`, evidence notes, an accountable role and a target date for the room to accept, change or reject. The export is validated with the board's own field rules before it is written.

In the board, choose **Merge with my entries**, then **Import file** and select `.artifacts/62-capstone/board-import.json`.

#%% code
missing = [r["lab"] for r in pack["sections"]["prior_evidence"] if r["status"] == "missing"]
drafts_missing = [n for n, d in (("hold note", hold_note), ("SAR draft", sar_draft)) if not d["made"]]
partial_note = ("Partial: not made: " + ", ".join(drafts_missing) + ". ") if drafts_missing else ""
if sar_source == "template_after_failed_grounding":
    partial_note += "SAR draft failed grounding. The template was used. "
entries = {
    "OPS-009": {"status": "not-reviewed", "suggestedStatus": "in-progress", "owner": "Model-risk lead",
                "targetDate": "2027-01-29",
                "notes": partial_note + f"Capstone pack for {customer['customer_id']}: digests "
                         + ", ".join(f"{k}={v[:8]}" for k, v in pack["digests"].items())[:700]},
    "ORC-006": {"status": "not-reviewed", "suggestedStatus": "in-progress", "owner": "BSA officer",
                "targetDate": "2027-01-15",
                "notes": f"{alert_id} used {sar_source}. Grounding {review.grounding}. "
                         "Analyst approval refused. BSA officer released to case file."},
    "TLS-002": {"status": "not-reviewed", "suggestedStatus": "in-progress", "owner": "Payments operations lead",
                "targetDate": "2027-01-15",
                "notes": "; ".join(f"{r['payment_id']} {r['agent_approve']}/{r['release']}" for r in payments)},
    "OPS-002": {"status": "not-reviewed", "suggestedStatus": "in-progress", "owner": "FinOps analyst",
                "targetDate": "2027-01-29",
                "notes": f"This run USD {cost['this_run']['estimated_usd']} over {cost['this_run']['requests']} draft "
                         "requests (an upper bound if any failed); "
                         "D08 cost per case recorded for the case agents."},
    "OPS-008": {"status": "not-reviewed", "suggestedStatus": "follow-up" if missing else "in-progress",
                "owner": "Workshop sponsor", "targetDate": "2027-02-26",
                "notes": ("Missing earlier evidence: " + "; ".join(missing)) if missing else "All earlier evidence present."},
}
board = capstone.board_import(entries, exported_on=pack["generated_on"])
(out_dir / "board-import.json").write_text(json.dumps(board, indent=2), encoding="utf-8")
for pillar, body in board["workshopImport"]["configuration"]["pillars"].items():
    print(pillar, sorted(body["taskOverrides"]))
try:
    capstone.board_import({"OPS-009": {"status": "completed"}}, exported_on=pack["generated_on"])
except ValueError as exc:
    print("refused as expected:", exc)
if client is not None:
    client.close()

#%% md
## Debrief with the control owner

The name score falls below the screening threshold, but an open case still triggers CP-8. Financial Crime Compliance must clear it before the credit officer can decide. A checker can satisfy the payment rule for a human without clearing the loan hold. The agent can neither approve nor release.

1. On the same workshop board, use **Merge with my entries** to import the challenge file `.artifacts/payment-challenge/board-import.json` and the step 8 file, once each. Keep both files local. If you skipped step 8, use just the challenge file and flag the missing evidence.
2. Open **TLS-002**. Find `checker_required` at exactly USD 10,000 and `agent_never_releases` with a checker. If you imported both files, point to a step 4 payment ID and its `agent_never_approves` result too.
3. Ask the human owner to confirm a date to review the gate evidence. Resolve any proposed owner, date or follow-up changes with the group. A new task stays **Not Reviewed** until someone reviews it. Export the board before leaving.

## Why this works

The crosswalk gives every dataset one key, so the same customer can be followed across systems without joining on names. Each control lives where it can be tested without a model: the screen, the CP-8 route, POL-PAY-001 and the SAR authority check are plain code from earlier labs. Claude adds value where language matters (the hold note and the narrative) and its output is checked: citations must name a supplied source and every transaction id must be in the evidence. The digests let an examiner confirm the pack was not edited after it was generated.

## Security and responsible-AI checkpoint

- Every decision belongs to a person: the credit officer (CP-9), the payments checker (POL-PAY-001) and the BSA officer (SAR). The model cannot approve, release or file.
- Do not tell the customer about the AML alert. The hold note is internal and says only that a hold applies.
- Prompts carry only computed facts, policy text and record ids. Approver names, emails and full routing numbers stay out.
- The pack reports missing evidence as missing. Never reconstruct a trace or an evaluation result for an examiner.
- Read the [responsible-AI guidance](../docs/governance/responsible-ai.md) and the [data-handling rules](../docs/governance/data-handling.md).

## Knowledge check

1. Why does the loan packet stop at CP-8 even though the borrower's debt service coverage passes?
2. Why is the analyst's approval of the SAR draft refused?
3. What does a section digest prove, and what does it not prove?
4. Why does the board import keep every status at Not Reviewed?

<details><summary>Answers</summary>

1. Routing checks CP-8 first, and an open financial-crime case holds approval until Financial Crime Compliance clears it.
2. The D03 alert requires the BSA officer's authority; the lab 46 decision function checks that in code.
3. It proves the section has not changed since the pack was generated. It does not prove the content was correct.
4. A suggestion is not a review. The control owner accepts or rejects it explicitly in the room.

</details>

## Stretch challenge (optional)

Repeat the replay for anchor A3 (Kestrel Freight GmbH): `capstone.anchor_links("A3")` lists its records. Its screen is a potential match that Financial Crime Compliance must disposition. No extra model calls are needed for the screen.

## Validation and cleanup

Run `python scripts/run_notebooks.py --match 62-front-door-to-examiner --timeout 600`.
Local evidence: `.artifacts/62-capstone/examiner-pack.json` and `.artifacts/62-capstone/board-import.json`. No Azure resource is created.
Before you leave, walk through the [final cleanup inventory](../docs/delivery/cleanup.md#capstone-and-final-cleanup-62) for every lab you ran. No deletion code is included.

## Accessibility

Every printed line names its unit (USD, tokens) and record id. The diagram has a full text equivalent, and tables carry the same information without relying on colour. Model text is ordinary selectable text.

## References

- [Claude in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/foundry-models/how-to/use-foundry-models-claude)
- [Search result content blocks](https://docs.claude.com/en/docs/build-with-claude/search-results)
- [SR 26-2 model risk management](https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm)
- [FinCEN SAR filing](https://www.fincen.gov/resources/filing-information)

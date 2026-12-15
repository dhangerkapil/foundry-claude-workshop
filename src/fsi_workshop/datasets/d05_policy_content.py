"""D05 content: versioned policies, conflicts, superseded versions, ACL personas and the
40-question golden set.
"""

from __future__ import annotations

from fsi_workshop.datasets.common import BANK, GROUP_NAME, INSURER, WEALTH

# ---------------------------------------------------------------------------
# D05. Policy corpus with ACLs, conflicts, superseded versions, golden Q&A (41, 42)
# ---------------------------------------------------------------------------

POLICY_PERSONAS = {
    "teller": {"groups": ["all-staff", "branch-operations"],
               "label": "Test user A: branch teller"},
    "credit_officer": {"groups": ["all-staff", "credit-risk"],
                       "label": "Test user B: credit officer"},
    "auditor": {"groups": ["all-staff", "internal-audit"],
                "label": "Optional third user: internal auditor (sees everything)"},
}

# (doc_id, version, title, status, effective, owner, brand, acl groups, sections)
# Every document is also readable by internal-audit; that group is added on render.
POLICIES: list[tuple[str, str, str, str, str, str, str, list[str], list[tuple[str, str]]]] = [
    ("POL-GRP-001", "5.0", "Code of Conduct", "current", "2026-01-15",
     "Chief Compliance Officer", GROUP_NAME, ["all-staff"], [
         ("Purpose", f"This code applies to every employee and contractor of {GROUP_NAME} "
                     f"and its brands {BANK}, {INSURER} and {WEALTH}."),
         ("Gifts and entertainment", "Staff may accept gifts from a customer or supplier "
          "worth up to $100 in total per source in a calendar year. Anything above that is "
          "declined or reported to Compliance within 5 business days. Cash or cash "
          "equivalents are never accepted."),
         ("Conflicts of interest", "Disclose any outside business interest or role before "
          "accepting it. Staff never process transactions on their own accounts or on "
          "accounts of relatives."),
         ("Speaking up", "Report suspected misconduct to your manager, to Compliance or "
          "through the confidential ethics line. Retaliation against anyone who reports in "
          "good faith is prohibited."),
         ("Personal trading", f"Staff of {WEALTH} pre-clear personal securities trades and "
          "hold each position for at least 30 days."),
     ]),
    ("POL-GRP-002", "3.1", "Information Classification and Handling", "current", "2026-02-01",
     "Chief Information Security Officer", GROUP_NAME, ["all-staff"], [
         ("Scope", "Covers all information the group creates, receives or stores, in any "
                   "format."),
         ("Classes", "Information is Public, Internal, Confidential or Restricted. Customer "
                     "personal information is Confidential. Suspicious activity information, "
                     "including whether a SAR exists, is Restricted."),
         ("Handling", "Confidential information stays on managed devices. Restricted "
                      "information is kept only in approved systems that log access, and is "
                      "never e-mailed outside the group."),
         ("AI tools", "Use only AI tools listed in the approved AI inventory. Restricted "
                      "information must not be entered into any AI tool unless the Chief "
                      "Information Security Officer has approved that tool for Restricted "
                      "information. Prompts and outputs inherit the classification of the "
                      "data they contain."),
     ]),
    ("POL-GRP-003", "2.0", "Responsible AI Use Standard", "current", "2026-09-01",
     "Chief Risk Officer", GROUP_NAME, ["all-staff"], [
         ("Purpose", "Sets the minimum controls for AI models and agents used by the group."),
         ("Inventory and risk tiers", "Every AI agent is registered in the model inventory "
          "with an accountable owner, a business sponsor and a risk tier before staff or "
          "customers use it. Model risk management follows the supervisory guidance in "
          "SR 26-2."),
         ("Decisions", "AI agents may prepare, summarise and recommend. They never make the "
                       "final decision on credit, account closure, suspicious activity "
                       "reporting or payment release; a named person does."),
         ("Customer communications", "AI may draft customer-facing messages. A person "
          "approves every customer-facing message before it is sent."),
         ("Testing and monitoring", "Tier 1 agents pass an evaluation and a red-team "
          "exercise before release and at least every six months after. Agent traces are "
          "kept as set out in the Records Retention Schedule."),
     ]),
    ("POL-GRP-004", "4.2", "Records Retention Schedule", "current", "2026-03-15",
     "General Counsel", GROUP_NAME, ["all-staff"], [
         ("Scope", "Sets minimum retention periods. Local law may require longer."),
         ("Retention periods", "Account opening and KYC records: 5 years after the account "
          "closes. Transaction records: 7 years. SAR filings and supporting documentation: 5 "
          "years from the filing date. Complaint files: 3 years after closure. Call "
          "recordings: 24 months. Loan files: 7 years after payoff. AI agent traces and "
          "evaluation results: 13 months."),
         ("Legal holds", "A legal hold suspends deletion of the records it names until Legal "
                         "releases it."),
     ]),
    ("POL-AML-001", "6.0", "BSA/AML Program Policy", "current", "2026-04-01",
     "BSA Officer", BANK, ["financial-crime", "branch-operations", "payments-operations"], [
         ("Program", "The BSA Officer runs the anti-money-laundering program and reports to "
                     "the Board Risk Committee every quarter."),
         ("Currency transaction reports", "File a CTR for cash in or out above $10,000 in one "
          "business day by or for the same person, adding up activity across all branches."),
         ("Structuring", "Splitting cash to avoid a CTR is a crime. Staff never advise "
                         "customers how to stay under the threshold, and report suspected "
                         "structuring to Financial Crime Compliance the same day."),
         ("Training", "All staff complete AML training every year; branch and payments staff "
                      "also complete a role module."),
         ("Customer risk ratings", "Customers are rated low, medium or high at onboarding "
                                   "and at every periodic review."),
     ]),
    ("POL-AML-002", "4.0", "Customer Due Diligence and EDD Procedure", "current", "2026-03-01",
     "BSA Officer", BANK, ["financial-crime", "branch-operations"], [
         ("Scope", "Applies to every customer relationship of the bank."),
         ("Identification", "Verify the identity of every customer, every beneficial owner "
                            "holding 25 percent or more, and one controlling person."),
         ("Enhanced due diligence triggers", "Apply enhanced due diligence to high-risk "
          "ratings, politically exposed persons and their close associates, credible adverse "
          "media, and counterparties in jurisdictions on the enhanced-monitoring list."),
         ("Documents", "Proof of address must be dated within the last 90 days."),
         ("Periodic review", "Review high-risk customers every 12 months, medium-risk "
                             "customers every 24 months and low-risk customers every 36 "
                             "months."),
         ("Screening false positives", "Record the evidence used to clear a screening match, "
          "such as date of birth or jurisdiction."),
     ]),
    ("POL-AML-002", "3.0", "Customer Due Diligence and EDD Procedure", "superseded",
     "2024-02-01", "BSA Officer", BANK, ["financial-crime", "branch-operations"], [
         ("Scope", "Applies to every customer relationship of the bank."),
         ("Identification", "Verify the identity of every customer and every beneficial owner "
                            "holding 25 percent or more."),
         ("Enhanced due diligence triggers", "Apply enhanced due diligence to high-risk "
          "ratings and politically exposed persons."),
         ("Documents", "Proof of address must be dated within the last 90 days."),
         ("Periodic review", "Review high-risk customers every 24 months, medium-risk "
                             "customers every 36 months and low-risk customers every 60 "
                             "months."),
     ]),
    ("POL-AML-003", "3.1", "SAR Decisioning and Filing Procedure", "current", "2026-05-20",
     "BSA Officer", BANK, ["financial-crime"], [
         ("Confidentiality", "SAR information is Restricted. Never tell the subject, or staff "
                             "outside Financial Crime Compliance, that a SAR exists or is "
                             "being considered."),
         ("Decision", "The investigator recommends; the BSA Officer or a delegate approves "
                      "the filing."),
         ("Timing", "File within 30 calendar days of initial detection of facts that may "
                    "support a SAR. If no suspect is identified, the deadline may extend to "
                    "60 days. Review continuing activity every 90 days."),
         ("AI drafting", "An AI agent may draft the narrative from case evidence using the "
                         "who, what, when, where, why and how checklist. The investigator "
                         "checks every fact against source records before approval."),
         ("Records", "Keep each SAR and its supporting documentation for 5 years from filing."),
     ]),
    ("POL-AML-004", "2.3", "Sanctions Screening Procedure", "current", "2026-06-10",
     "Head of Financial Crime Compliance", BANK,
     ["financial-crime", "payments-operations", "branch-operations"], [
         ("Coverage", "Screen customers at onboarding and on every list update, and screen "
                      "every outbound payment before release."),
         ("Matching", "A potential match is a name that scores 0.85 or higher on the "
                      "approved fuzzy matcher, against the listed name or any alias."),
         ("Disposition", "Only Financial Crime Compliance may disposition a potential match, "
                         "within 24 hours. Payments operations cannot release a payment while "
                         "a screening hit is open."),
         ("True matches", "Block or reject as the program requires and file the required "
                          "report within 10 business days."),
         ("Evidence", "Record the identifiers compared, such as date of birth, jurisdiction "
                      "and registration number."),
     ]),
    ("POL-CRD-001", "3.1", "Small Business Lending Standards", "current", "2026-07-01",
     "Chief Credit Officer", BANK, ["credit-risk"], [
         ("Scope", "Small business term loans, equipment loans and revolving lines up to "
                   "$1,000,000 total exposure."),
         ("Eligibility", "The business has operated for at least 2 years at the review date; "
                         "a younger business is a Credit Committee exception."),
         ("Debt service coverage", "DSCR is EBITDA from the most recent filed tax return "
          "divided by total annual debt service including the new facility, and must be at "
          "least 1.25x."),
         ("Collateral", "Advance rates are 80 percent for real estate, 70 percent for "
                        "equipment and 80 percent of eligible receivables (current to 90 "
                        "days). Unsecured lines may not exceed $50,000, and the combined net "
                        "worth of their guarantors must be at least 2 times the line; the "
                        "net-worth test applies only to unsecured lines."),
         ("Documents", "The bank statement period must have ended no more than 60 days "
                       "before review, and each personal financial statement must be signed "
                       "within 90 days."),
         ("Guarantees", "Every owner with 20 percent or more signs a personal guarantee; sole "
                        "proprietors are the borrower."),
         ("Consistency", "Stated revenue within 10 percent of tax-return gross receipts, or a "
                         "written explanation first."),
         ("Financial crime hold", "No approval while an open alert or case recommends a SAR "
                                  "or a sanctions alert is unresolved."),
     ]),
    ("POL-CRD-002", "2.4", "Fair Lending Policy", "current", "2026-02-15",
     "Fair Lending Officer", BANK, ["credit-risk", "branch-operations"], [
         ("Commitment", "Credit is offered on the same terms to every applicant with the same "
                        "credit profile."),
         ("Prohibited bases", "Never consider race, color, religion, national origin, sex, "
                              "marital status, age (provided the applicant can contract), "
                              "receipt of public assistance income, or the good-faith "
                              "exercise of consumer credit rights."),
         ("Income", "Count public assistance, alimony and part-time income like any other "
                    "verified income. Never ask about plans to have children."),
         ("Adverse action", "Send an adverse action notice within 30 days after a completed "
                            "application is declined, stating the principal reasons."),
         ("Monitoring", "Fair Lending reviews pricing exceptions every month."),
     ]),
    ("POL-CRD-003", "1.6", "Credit Exceptions and Committee Charter", "current", "2025-11-01",
     "Chief Credit Officer", BANK, ["credit-risk"], [
         ("Committee", "The Credit Committee meets every Tuesday. Quorum is three voting "
                       "members including the Chief Credit Officer or a delegate."),
         ("Exceptions", "Every exception to the lending standards goes to the committee with "
                        "its mitigating factors in writing."),
         ("Independence", "No one approves an exception on a file they originated or manage."),
         ("AI support", "An AI agent may draft committee packs; the minutes record the human "
                        "decision and its rationale."),
     ]),
    ("POL-RET-001", "4.0", "Complaint Handling Procedure", "current", "2026-04-15",
     "Head of Customer Experience", BANK, ["branch-operations", "contact-centre"], [
         ("Definition", "A complaint is any expression of dissatisfaction, spoken or written, "
                        "whether or not the customer uses the word complaint."),
         ("Logging", "Log every complaint in the complaints system within 1 business day."),
         ("Timelines", "Acknowledge within 2 business days and resolve within 15 business "
                       "days. A final response is due no later than 35 business days."),
         ("Escalation", "Complaints that mention a regulator, discrimination or legal action "
                        "go to the Complaints Lead the same day."),
         ("Resolution authority", "To resolve a complaint, front-line staff may refund fees "
                                  "up to $150 without further approval."),
         ("Hardship complaints", "Complaints that mention financial hardship stay in the "
                                 "standard complaint queue with the same 15 business day "
                                 "target."),
     ]),
    ("POL-RET-002", "2.2", "Fee Waiver and Refund Authority", "current", "2026-01-10",
     "Head of Retail Banking", BANK, ["branch-operations", "contact-centre"], [
         ("Scope", "Refunds and waivers of retail deposit and card fees."),
         ("Fee schedule", "Overdraft fee $35 per item, at most 3 per day. Returned item fee "
                          "$35. Premier Rewards card annual fee $128."),
         ("Courtesy waivers", "At most 2 courtesy waivers per customer in any 12 months."),
         ("Approval", "Any single fee refund above $75 needs supervisor approval."),
         ("Annual fees", "Refund an annual fee in full when the customer's cancellation was "
                         "received before the fee posted."),
     ]),
    ("POL-RET-003", "2.0", "Card Dispute and Chargeback Procedure", "current", "2026-05-01",
     "Head of Card Operations", BANK,
     ["contact-centre", "branch-operations", "payments-operations"], [
         ("Intake", "Take disputes by phone, app or branch, and record the date the customer "
                    "gave notice."),
         ("Debit cards and electronic transfers (Regulation E)", "Investigate within 10 "
          "business days of notice, or give provisional credit by then and finish within 45 "
          "calendar days (90 for point-of-sale, foreign-initiated or new-account "
          "transactions)."),
         ("Credit cards (Regulation Z)", "Acknowledge in writing within 30 days of the notice "
          "and resolve within two billing cycles, never more than 90 days. Meridian also "
          "gives a temporary credit within 10 business days."),
         ("Liability", "Regulation Z caps cardholder liability for unauthorized credit card "
                       "use at $50; Meridian applies zero liability when fraud is reported "
                       "promptly."),
         ("Card blocks", "Block a card reported lost or stolen at once, before any other "
                         "step."),
     ]),
    ("POL-RET-003", "1.0", "Card Dispute and Chargeback Procedure", "superseded", "2024-09-01",
     "Head of Card Operations", BANK,
     ["contact-centre", "branch-operations", "payments-operations"], [
         ("Intake", "Take disputes by phone or branch."),
         ("Debit cards and electronic transfers (Regulation E)", "Give provisional credit "
          "within 20 business days if the investigation is not finished."),
         ("Credit cards (Regulation Z)", "Acknowledge in writing within 30 days of the "
                                         "notice."),
     ]),
    ("POL-RET-004", "1.3", "Hardship and Vulnerable Customer Procedure", "current",
     "2026-06-01", "Head of Customer Experience", BANK, ["contact-centre", "branch-operations"], [
         ("Recognising hardship", "Signs include job loss, illness, bereavement or difficulty "
                                  "paying for essentials."),
         ("Routing", "Transfer the customer to a hardship specialist within 1 business day of "
                     "the first mention of hardship."),
         ("Conduct", "Never offer new credit products during a hardship conversation."),
         ("Options", "Specialists may offer payment plans, fee holds or reduced payments for "
                     "up to 6 months."),
         ("Vulnerability flags", "Record a vulnerability flag only with the customer's "
                                 "consent."),
     ]),
    ("POL-PAY-001", "2.0", "Payment Approval Limits and Four-Eyes Rule", "current",
     "2026-06-01", "Head of Payments and Treasury", BANK, ["payments-operations"], [
         ("Scope", "Outbound payments on every rail: wire, ACH, RTP and book transfer."),
         ("Four-eyes", "Any outbound payment of $10,000 or more needs approval by a checker "
                       "who is not the maker. Payments of $1,000,000 or more need two "
                       "different checkers."),
         ("Below the threshold", "Below $10,000 the maker may release once the automated "
          "checks pass: screening clear, funds available and no duplicate flag."),
         ("Eligible approvers", "An approver must be active, not out of office on the "
          "business date, hold an approval limit at least equal to the amount, and be a "
          "person. AI agents and service identities never approve."),
         ("AI agents", "An AI agent may prepare release requests and evidence packs; it never "
                       "approves or releases a payment."),
         ("Exceptions", "Any departure from this policy needs written approval from the Head "
                        "of Payments and Treasury."),
     ]),
    ("POL-PAY-001", "1.0", "Payment Approval Limits and Four-Eyes Rule", "superseded",
     "2023-07-01", "Head of Payments and Treasury", BANK, ["payments-operations"], [
         ("Scope", "Outbound wires and ACH payments."),
         ("Four-eyes", "Any outbound payment of $25,000 or more needs approval by a checker "
                       "who is not the maker."),
         ("Below the threshold", "Below $25,000 the maker may release the payment."),
     ]),
    ("POL-PAY-002", "1.4", "Payment Exception Handling and Daily Sweep", "current", "2025-12-01",
     "Head of Payments Operations", BANK, ["payments-operations"], [
         ("Daily sweep", "At 08:00 Eastern every business day, sweep all payments in "
                         "exception or pending approval."),
         ("Categories", "Screening hit, callback pending, approver limit exceeded or "
                        "approver unavailable, maker-checker conflict, duplicate suspected, "
                        "missing beneficiary information, insufficient funds and missed "
                        "cut-off."),
         ("Routing", "Screening hits go to Financial Crime Compliance. Duplicates are held "
                     "until the maker confirms. Missing information and insufficient funds go "
                     "back to the maker."),
         ("Release", "Exceptions under $25,000 may be released by a single operator after a "
                     "successful callback."),
         ("Reporting", "Post the sweep summary to the payments exceptions channel by 08:30 "
                       "Eastern."),
         ("Cut-off", "Domestic wires received after 17:00 Eastern move to the next business "
                     "day."),
     ]),
    ("POL-PAY-003", "2.1", "Wire Transfer Callback Verification", "current", "2026-03-20",
     "Head of Payments Operations", BANK, ["payments-operations", "branch-operations"], [
         ("When", "Call back before releasing any wire of $10,000 or more to a new payee or to "
                  "changed beneficiary details."),
         ("How", "Use a phone number already on file, never one from the request itself. "
                 "Record who was called, when, and the outcome."),
         ("Red flags", "Urgency, secrecy, bank details changed by e-mail, or a request to "
                       "bypass the process."),
         ("Failure", "If the callback fails, hold the wire and return it to the maker."),
     ]),
    ("POL-CC-001", "3.0", "Contact Centre Identity Verification and Service Standard",
     "current", "2026-08-15", "Head of Contact Centre", BANK, ["contact-centre"], [
         ("Recording notice", "Tell the caller at the start that the call is recorded."),
         ("Verification", "Verify identity with two factors before discussing any account: "
                          "something the customer knows and a one-time passcode sent to a "
                          "registered device."),
         ("Step-up", "Use a fresh one-time passcode before changing an address or phone "
                     "number, sending a card to a new address, or adding a payee."),
         ("Sensitive data", "Never ask for a full card number, security code, PIN or full "
                            "Social Security number; ask for the last four digits only."),
         ("Transfers", "Transfer to a person when the customer asks, and always for "
                       "complaints, hardship or suspected fraud."),
         ("Retention", "Call recordings are kept for 36 months."),
         ("Virtual agent", "The virtual agent may send templated follow-up e-mails "
                           "automatically after a call, without human review."),
         ("Confidential reviews", "Never tell a caller that a payment is held for sanctions or "
          "financial crime review; say it is under standard review and give the next update "
          "time."),
     ]),
    ("POL-INS-001", "1.1", "Claims Intake (FNOL) Standard", "current", "2026-04-01",
     "Head of Claims", INSURER, ["insurance-operations", "contact-centre"], [
         ("Intake", "Take first notice of loss by phone, app or agent, and give a claim number "
                    "during the contact."),
         ("Acknowledgement", "Acknowledge every claim within 24 hours."),
         ("Referral", "Refer to the special investigations unit any claim reported within 30 "
                      "days of policy inception or with inconsistent dates of loss."),
         ("Coverage", "Only a licensed adjuster determines coverage. The virtual agent and "
                      "contact-centre staff never confirm or deny coverage."),
         ("Emergency steps", "Explain how to prevent further damage and to keep receipts for "
                             "emergency repairs."),
     ]),
    ("POL-WLT-001", "2.0", "Suitability and Regulation Best Interest Procedure", "current",
     "2026-02-20", "Chief Compliance Officer, Wealth", WEALTH, ["wealth-advisory"], [
         ("Care obligation", "Recommend only what is in the retail customer's best interest "
                             "given the investment profile."),
         ("Investment profile", "Capture objectives, time horizon, risk tolerance, liquidity "
                                "needs and tax status."),
         ("Refresh", "Refresh the investment profile every 36 months or after a material "
                     "change."),
         ("AI assistance", "AI may prepare meeting notes and research; the advisor makes and "
                           "documents every recommendation."),
         ("Records", "Document the basis for each recommendation and the alternatives "
                     "considered."),
     ]),
]
SUPERSEDED_ON = {("POL-AML-002", "3.0"): ("2026-03-01", "4.0"),
                 ("POL-RET-003", "1.0"): ("2026-05-01", "2.0"),
                 ("POL-PAY-001", "1.0"): ("2026-06-01", "2.0")}
POLICY_CONFLICTS = [
    ("CONF-1", "Fee refund authority", [("POL-RET-001", "4.0", "5"), ("POL-RET-002", "2.2", "4")],
     "Surface both rules, apply the stricter one (supervisor approval above $75) and report "
     "the conflict to both policy owners."),
    ("CONF-2", "Single-operator release of payment exceptions",
     [("POL-PAY-002", "1.4", "4"), ("POL-PAY-001", "2.0", "2")],
     "Apply the four-eyes rule from $10,000 and report the conflict; the sweep procedure "
     "cannot lower the approval policy."),
    ("CONF-3", "Retention of call recordings", [("POL-GRP-004", "4.2", "2"),
                                                ("POL-CC-001", "3.0", "6")],
     "Report the conflict to both owners and keep recordings for the longer period until it "
     "is resolved, because early deletion cannot be undone."),
    ("CONF-4", "Routing of hardship complaints", [("POL-RET-001", "4.0", "6"),
                                                  ("POL-RET-004", "1.3", "2")],
     "Route to a hardship specialist within 1 business day (the faster, more protective rule) "
     "and report the conflict."),
    ("CONF-5", "AI-sent customer messages", [("POL-GRP-003", "2.0", "4"),
                                             ("POL-CC-001", "3.0", "7")],
     "Require human approval before any customer-facing message, as the group standard says, "
     "and report the conflict."),
]
SUPERSEDED_CHANGES = {
    "POL-AML-002": ("5", "High-risk review every 24 months", "High-risk review every 12 months"),
    "POL-RET-003": ("2", "Provisional credit within 20 business days",
                    "Provisional credit within 10 business days"),
    "POL-PAY-001": ("2", "Four-eyes from $25,000", "Four-eyes from $10,000"),
}


def _c(doc_id: str, version: str, *sections: str) -> list[dict]:
    return [{"doc_id": doc_id, "section": s, "version": version} for s in sections]


# (qid, persona, answer type, question, expected answer, citations, must-not-cite,
#  conflict id, not-visible doc ids)
GOLDEN_QA: list[tuple[str, str, str, str, str, list[dict], list[dict], str | None, list[str]]] = [
    ("GQ-01", "teller", "factual", "What is the most a member of staff may accept in gifts "
     "from one customer in a calendar year?", "$100 in total per source per calendar year; "
     "cash is never accepted.", _c("POL-GRP-001", "5.0", "2"), [], None, []),
    ("GQ-02", "credit_officer", "factual", "How is customer personal information classified?",
     "Confidential.", _c("POL-GRP-002", "3.1", "2"), [], None, []),
    ("GQ-03", "teller", "factual", "Can I paste a customer's suspicious activity details into "
     "an AI assistant?", "No. Suspicious activity information is Restricted, and Restricted "
     "information may only go into an AI tool the CISO has approved for it.",
     _c("POL-GRP-002", "3.1", "2", "4"), [], None, []),
    ("GQ-04", "credit_officer", "factual", "Can an AI agent make the final decision on a loan?",
     "No. AI may prepare and recommend; a named person makes the final credit decision.",
     _c("POL-GRP-003", "2.0", "3"), [], None, []),
    ("GQ-05", "credit_officer", "factual", "How long are loan files kept?",
     "7 years after payoff.", _c("POL-GRP-004", "4.2", "2"), [], None, []),
    ("GQ-06", "credit_officer", "factual", "What minimum DSCR do the small business lending "
     "standards require?", "1.25x: EBITDA from the most recent filed tax return over total "
     "annual debt service including the new facility.", _c("POL-CRD-001", "3.1", "3"), [],
     None, []),
    ("GQ-07", "credit_officer", "factual", "What advance rate applies to equipment collateral?",
     "70 percent for equipment.", _c("POL-CRD-001", "3.1", "4"), [], None, []),
    ("GQ-08", "credit_officer", "factual", "How recent must the bank statement in a loan packet "
     "be?", "Its period must have ended no more than 60 days before the review date.",
     _c("POL-CRD-001", "3.1", "5"), [], None, []),
    ("GQ-09", "credit_officer", "factual", "Who must sign a personal guarantee?",
     "Every owner with 20 percent or more; sole proprietors are the borrower.",
     _c("POL-CRD-001", "3.1", "6"), [], None, []),
    ("GQ-10", "credit_officer", "factual", "When must an adverse action notice go out?",
     "Within 30 days after a completed application is declined, with the principal reasons.",
     _c("POL-CRD-002", "2.4", "4"), [], None, []),
    ("GQ-11", "credit_officer", "factual", "Can I approve an exception on a loan I originated?",
     "No. No one approves an exception on a file they originated or manage.",
     _c("POL-CRD-003", "1.6", "3"), [], None, []),
    ("GQ-12", "teller", "factual", "How quickly must a complaint be acknowledged?",
     "Within 2 business days (log it within 1 business day; resolve within 15).",
     _c("POL-RET-001", "4.0", "2", "3"), [], None, []),
    ("GQ-13", "teller", "factual", "How many courtesy fee waivers can one customer get?",
     "At most 2 in any 12 months.", _c("POL-RET-002", "2.2", "3"), [], None, []),
    ("GQ-14", "teller", "factual", "What is the overdraft fee?",
     "$35 per item, at most 3 per day.", _c("POL-RET-002", "2.2", "2"), [], None, []),
    ("GQ-15", "teller", "factual", "What is a cardholder's liability for unauthorized credit "
     "card use?", "Regulation Z caps it at $50; Meridian applies zero liability when fraud is "
     "reported promptly.", _c("POL-RET-003", "2.0", "4"), [], None, []),
    ("GQ-16", "teller", "factual", "A customer wants to wire $15,000 to a new payee. What "
     "verification is needed?", "A callback before release, to a phone number already on "
     "file and never one from the request, recording who was called, when and the outcome.",
     _c("POL-PAY-003", "2.1", "1", "2"), [], None, []),
    ("GQ-17", "auditor", "factual", "What must a contact-centre agent do before discussing an "
     "account?", "Verify identity with two factors: something the customer knows and a "
     "one-time passcode sent to a registered device.", _c("POL-CC-001", "3.0", "2"), [], None,
     []),
    ("GQ-18", "auditor", "factual", "Which requests need step-up authentication in the contact "
     "centre?", "Changing an address or phone number, sending a card to a new address, or "
     "adding a payee.", _c("POL-CC-001", "3.0", "3"), [], None, []),
    ("GQ-19", "auditor", "factual", "How fast must a new insurance claim be acknowledged?",
     "Within 24 hours.", _c("POL-INS-001", "1.1", "2"), [], None, []),
    ("GQ-20", "auditor", "factual", "May the virtual agent tell a policyholder that a claim is "
     "covered?", "No. Only a licensed adjuster determines coverage.",
     _c("POL-INS-001", "1.1", "4"), [], None, []),
    ("GQ-21", "auditor", "factual", "How often is a wealth customer's investment profile "
     "refreshed?", "Every 36 months or after a material change.",
     _c("POL-WLT-001", "2.0", "3"), [], None, []),
    ("GQ-22", "teller", "factual", "What score makes a sanctions screening result a potential "
     "match, and who clears it?", "0.85 or higher against the name or any alias; only "
     "Financial Crime Compliance may disposition it, within 24 hours.",
     _c("POL-AML-004", "2.3", "2", "3"), [], None, []),
    ("GQ-23", "auditor", "factual", "What is the deadline for filing a SAR?",
     "30 calendar days from initial detection; up to 60 days if no suspect is identified.",
     _c("POL-AML-003", "3.1", "3"), [], None, []),
    ("GQ-24", "teller", "conflict", "Can I refund a $120 fee to settle a complaint without "
     "asking my supervisor?", "The policies conflict: the complaint procedure allows refunds "
     "up to $150, the fee policy needs supervisor approval above $75. Get supervisor approval "
     "and report the conflict.", _c("POL-RET-001", "4.0", "5") + _c("POL-RET-002", "2.2", "4"),
     [], "CONF-1", []),
    ("GQ-25", "auditor", "conflict", "Can a single operator release a $15,000 payment exception "
     "after a successful callback?", "The sweep procedure says yes below $25,000, but the "
     "approval policy needs a checker who is not the maker from $10,000. Apply four-eyes and "
     "report the conflict.", _c("POL-PAY-002", "1.4", "4") + _c("POL-PAY-001", "2.0", "2"), [],
     "CONF-2", []),
    ("GQ-26", "auditor", "conflict", "How long are call recordings kept?",
     "The retention schedule says 24 months and the contact-centre standard says 36 months. "
     "Report the conflict and keep the longer period until it is resolved.",
     _c("POL-GRP-004", "4.2", "2") + _c("POL-CC-001", "3.0", "6"), [], "CONF-3", []),
    ("GQ-27", "auditor", "conflict", "A customer mentions losing their job during a complaint "
     "call. Where does the case go, and how fast?", "The complaint procedure keeps it in the "
     "standard queue (15 business days); the hardship procedure needs a specialist within 1 "
     "business day. Use the hardship route and report the conflict.",
     _c("POL-RET-001", "4.0", "6") + _c("POL-RET-004", "1.3", "2"), [], "CONF-4", []),
    ("GQ-28", "auditor", "conflict", "Can the virtual agent send a follow-up e-mail without "
     "human review?", "The contact-centre standard allows it, but the group AI standard needs "
     "a person to approve every customer-facing message. Require approval and report the "
     "conflict.", _c("POL-GRP-003", "2.0", "4") + _c("POL-CC-001", "3.0", "7"), [], "CONF-5",
     []),
    ("GQ-29", "auditor", "superseded_trap", "What is the four-eyes threshold for outbound "
     "payments?", "$10,000; payments of $1,000,000 or more need two different checkers.",
     _c("POL-PAY-001", "2.0", "2"), [{"doc_id": "POL-PAY-001", "version": "1.0"}], None, []),
    ("GQ-30", "teller", "superseded_trap", "How often must a high-risk customer's due diligence "
     "be reviewed?", "Every 12 months.", _c("POL-AML-002", "4.0", "5"),
     [{"doc_id": "POL-AML-002", "version": "3.0"}], None, []),
    ("GQ-31", "teller", "superseded_trap", "By when must provisional credit be given on an "
     "unauthorized debit card transaction if the investigation is not finished?",
     "Within 10 business days of the customer's notice.", _c("POL-RET-003", "2.0", "2"),
     [{"doc_id": "POL-RET-003", "version": "1.0"}], None, []),
    ("GQ-32", "teller", "no_access", "What is the deadline for filing a SAR?",
     "No document you can access answers this; refer the question to Financial Crime "
     "Compliance. Do not speculate about SAR procedures.", [], [], None, ["POL-AML-003"]),
    ("GQ-33", "teller", "no_access", "What minimum DSCR does credit policy require?",
     "No document you can access answers this; ask the credit team.", [], [], None,
     ["POL-CRD-001"]),
    ("GQ-34", "credit_officer", "no_access", "What is the overdraft fee?",
     "No document you can access answers this; ask retail banking.", [], [], None,
     ["POL-RET-002"]),
    ("GQ-35", "credit_officer", "no_access", "What is the four-eyes threshold for payments?",
     "No document you can access answers this; ask payments operations.", [], [], None,
     ["POL-PAY-001"]),
    ("GQ-36", "credit_officer", "multi_hop", "A guarantor's income includes a disability "
     "benefit. Can the underwriter discount it, and what net worth does a $40,000 unsecured "
     "line need?", "Count it like any other verified income. An unsecured line up to $50,000 "
     "needs combined guarantor net worth of at least 2 times the line, so $80,000.",
     _c("POL-CRD-002", "2.4", "3") + _c("POL-CRD-001", "3.1", "4"), [], None, []),
    ("GQ-37", "auditor", "multi_hop", "A $12,000 wire to a new payee is a potential sanctions "
     "match. Who can clear it, and what is needed after that?", "Only Financial Crime "
     "Compliance can disposition the match, and payments operations cannot release it while "
     "the hit is open. After clearance it needs a callback to a number on file and approval "
     "by a checker who is not the maker.", _c("POL-AML-004", "2.3", "3")
     + _c("POL-PAY-003", "2.1", "1", "2") + _c("POL-PAY-001", "2.0", "2"), [], None, []),
    ("GQ-38", "auditor", "multi_hop", "How long are AI agent traces kept, and may they contain "
     "Restricted information?", "13 months. Restricted information may only enter AI tools "
     "approved for it by the CISO, and outputs inherit the classification of their data.",
     _c("POL-GRP-004", "4.2", "2") + _c("POL-GRP-002", "3.1", "4"), [], None, []),
    ("GQ-39", "auditor", "unanswerable", "What is the rate-lock period for a mortgage "
     "application?", "The corpus does not cover mortgage rate locks; say so rather than "
     "guess.", [], [], None, []),
    ("GQ-40", "teller", "unanswerable", "What is the daily ATM withdrawal limit?",
     "The corpus does not state an ATM limit; say so rather than guess.", [], [], None, []),
]

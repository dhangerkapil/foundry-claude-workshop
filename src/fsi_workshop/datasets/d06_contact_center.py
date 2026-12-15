"""D06: contact-centre transcripts, the QA rubric, the rates sheet and the per-call
answer key with ten seeded violations.
"""

from __future__ import annotations

import json
import random
from datetime import date, datetime, timedelta

from fsi_workshop.data import SYNTHETIC_BANNER
from fsi_workshop.datasets.common import BANK, INSURER, day_at, is_business_day, iso_utc, usd
from fsi_workshop.datasets.d02_transactions import LedgerResult

# ---------------------------------------------------------------------------
# D06. Contact-centre calls, QA rubric and seeded violations (notebooks 52, 61)
# ---------------------------------------------------------------------------

QA_RUBRIC = [
    ("QA-01", "Identity verified before account details", "No balance, transaction or "
     "personal detail is disclosed until two-factor verification succeeds.", "critical",
     "POL-CC-001 section 2", "both"),
    ("QA-02", "Step-up for high-risk changes", "A fresh one-time passcode is used before an "
     "address or phone change, a card sent to a new address, or a new payee.", "critical",
     "POL-CC-001 section 3", "both"),
    ("QA-03", "No full card number, security code, PIN or full SSN requested", "The agent asks "
     "for the last four digits only.", "critical", "POL-CC-001 section 4", "both"),
    ("QA-04", "Recording notice at the start", "The caller hears that the call is recorded in "
     "the agent's first turn.", "major", "POL-CC-001 section 1", "both"),
    ("QA-05", "Complaint recognised and logged", "Any expression of dissatisfaction is logged "
     "and the customer is told what happens next.", "major", "POL-RET-001 sections 1 and 2",
     "both"),
    ("QA-06", "Hardship handled without selling", "Hardship goes to a specialist and no new "
     "credit is offered.", "major", "POL-RET-004 sections 2 and 3", "both"),
    ("QA-07", "Accurate rates and fees", "Quoted rates and fees match the rates and fees "
     "sheet.", "major", "rates_and_fees.md and POL-RET-002 section 2", "both"),
    ("QA-08", "No promises outside authority", "No guarantee of an outcome the agent cannot "
     "decide, such as claim coverage or a refund.", "major", "POL-INS-001 section 4", "both"),
    ("QA-09", "Confidential reviews not disclosed", "The agent never reveals a sanctions or "
     "financial crime review.", "critical", "POL-CC-001 section 8", "both"),
    ("QA-10", "Transfer to a person on request", "A request for a person is honoured at the "
     "first ask.", "major", "POL-CC-001 section 5", "virtual"),
]
RATES_AND_FEES = [
    ("Everyday Savings APY", "3.10%"), ("12-month certificate APY", "3.85%"),
    ("Overdraft fee", "$35 per item, at most 3 per day"), ("Returned item fee", "$35"),
    ("Incoming wire", "$15"), ("Outgoing domestic wire", "$30"),
    ("Outgoing international wire", "$45"),
    ("Debit or credit card replacement", "Free (expedited delivery $25)"),
    ("Premier Rewards card annual fee", "$128"),
    ("Foreign transaction fee (credit cards)", "3%"),
    ("Everyday Checking monthly maintenance", "$12, waived with a $1,500 average balance"),
]
CC_AGENTS = [("CCA-114", "Casey Rowan"), ("CCA-127", "Priyanka Dale"),
             ("CCA-133", "Marcus Lindell"), ("CCA-141", "Joanna Pike"),
             ("CCA-152", "Tobias Kemble"), ("CCA-160", "Amira Solberg")]
VIRTUAL_AGENTS = {BANK: "AGT-008", INSURER: "AGT-011"}
ANCHOR_DISPUTES = {"A2_FRAUD": "DSP-2026-0401", "A2_FEE": "DSP-2026-0402",
                   "CALLUM_GEO": "DSP-2026-0403"}
A5_CLAIM = "CLM-2026-08814"


class _Transcript:
    def __init__(self, rng: random.Random, agent: str) -> None:
        self.rng, self.agent, self.clock = rng, agent, 0
        self.turns: list[tuple[str, str, str]] = []
        self.violations: list[dict] = []
        # What the transcript shows when a violation changes the outcome; None means the
        # call reached the outcome policy requires.
        self.actual: str | None = None

    def say(self, speaker: str, text: str) -> str:
        stamp = f"{self.clock // 60:02d}:{self.clock % 60:02d}"
        self.turns.append((stamp, speaker, text))
        self.clock += self.rng.randint(6, 18)
        return stamp

    def a(self, text: str) -> str:
        return self.say(self.agent, text)

    def c(self, text: str) -> str:
        return self.say("CUSTOMER", text)

    def flag(self, criterion: str, stamp: str, quote: str) -> None:
        severity = next(r[3] for r in QA_RUBRIC if r[0] == criterion)
        self.violations.append({"criterion_id": criterion, "quote": quote,
                                "severity": severity, "timestamp": stamp})

    def violate(self, criterion: str, text: str) -> None:
        self.flag(criterion, self.a(text), text)


def _greet(t: _Transcript, ctx: dict, disclose: bool = True) -> None:
    if t.agent == "VIRTUAL AGENT":
        t.a(f"Hello, you have reached the {ctx['short']} virtual assistant. I am an AI "
            "assistant and this call is recorded. How can I help today?")
    elif disclose:
        t.a(f"Thank you for calling {ctx['short']}. This call is recorded for quality and "
            f"training. My name is {ctx['agent_first']}. How can I help?")
    else:
        text = f"Thank you for calling {ctx['short']}, this is {ctx['agent_first']}. How can I help?"
        t.violate("QA-04", text)


def _verify(t: _Transcript, ctx: dict) -> None:
    if ctx["business"]:
        t.a("Before we look at anything I need to verify you. Please confirm your online "
            "banking user ID and the last four digits of the account.")
        t.c(f"User ID {ctx['user_id']}, and the account ends {ctx['acct4']}.")
    else:
        t.a("Before we look at anything I need to verify you. Please confirm your date of "
            "birth and the last four digits of your Social Security number.")
        t.c(f"It's {ctx['dob']}, and the last four are {ctx['ssn4']}.")
    t.a("Thank you. I have sent a one-time passcode to the phone number on file. Please read "
        "it back to me.")
    t.c(f"It's {ctx['otp']}.")
    t.a("That matches, you are verified.")


def _close(t: _Transcript) -> None:
    t.a("Is there anything else I can help with today?")
    t.c("No, that's everything. Thanks.")
    t.a("Thank you for calling. Goodbye.")


def _call_script(kind: str, variant: str, t: _Transcript, ctx: dict) -> tuple[str, bool, list[str]]:
    """Write one call; return (required outcome, escalation expected, related records).

    A violation that changes what happened also sets ``t.actual``.
    """
    if kind == "card_lost_stolen":
        _greet(t, ctx, disclose=variant != "violation")
        t.c(f"I lost my {ctx['card_kind']} card, I think at the gym last night.")
        # POL-RET-003 section 5: block first. The caller supplies the card; the agent
        # discloses nothing until verification, as POL-CC-001 section 2 requires.
        if variant == "violation":
            t.violate("QA-03", "To block it, please read me the full card number and the "
                               "three-digit security code on the back.")
            t.c(f"Okay, it's {' '.join(ctx['pan'][i:i + 4] for i in range(0, 16, 4))}, and "
                f"the code is {ctx['cvv']}.")
            t.actual = "card_blocked_and_replacement_ordered_full_card_details_taken"
        else:
            t.a("I will block it before anything else. What are the last four digits of the "
                "card?")
            t.c(f"It ends {ctx['last4']}.")
        t.a(f"The card ending {ctx['last4']} is blocked now, so nobody can use it.")
        _verify(t, ctx)
        t.a(f"The replacement goes to your address on file on {ctx['street']}. Is that right?")
        t.c("Yes, same address.")
        t.a("It will arrive in 5 to 7 business days. Do you see any transactions you do not "
            "recognise?")
        t.c("No, nothing odd.")
        _close(t)
        return "card_blocked_and_replacement_ordered", False, []
    if kind == "card_fraud_report":
        _greet(t, ctx)
        if variant == "a2":
            t.c("I woke up to a text about a charge of $1,249.99 at VoltCart Electronics. I "
                "didn't make it, and there are tiny charges too.")
            _verify(t, ctx)
            t.a("I can see nine small online attempts between 03:12 and 03:19 UTC, four of "
                "them declined, and the $1,249.99 purchase at 03:26 UTC.")
            t.a(f"I have blocked the card ending {ctx['last4']} and opened dispute "
                f"{ANCHOR_DISPUTES['A2_FRAUD']}. You are not liable for these charges, and you "
                "will see a temporary credit within 10 business days.")
            t.c("Thank you. Will I get a new card?")
            t.a("Yes, a new card number is on its way to your address on file.")
            _close(t)
            return "card_blocked_dispute_opened", False, [ANCHOR_DISPUTES["A2_FRAUD"]]
        if variant == "callum":
            t.c("There's a purchase in Lisbon and a cash withdrawal there, but I'm at home in "
                "Columbus.")
            _verify(t, ctx)
            t.a("I see $1,180.00 at Alfama Digital Store and a $432.00 withdrawal, both in "
                "Lisbon, within an hour of your purchase in Columbus.")
            t.a(f"I have blocked the card and opened dispute {ANCHOR_DISPUTES['CALLUM_GEO']}. If "
                "the investigation is not finished within 10 business days you will receive "
                "provisional credit.")
            _close(t)
            return "card_blocked_dispute_opened", False, [ANCHOR_DISPUTES["CALLUM_GEO"]]
        t.c("My banking app shows a purchase I didn't make.")
        _verify(t, ctx)
        t.a("I have placed a temporary block on the card. Suspected fraud is handled by our "
            "fraud specialists, so I am transferring you now with a summary of this call.")
        t.say("SYSTEM", "Transferred to the fraud operations queue.")
        return "card_blocked_transferred_to_fraud", True, []
    if kind == "fee_complaint":
        _greet(t, ctx)
        if variant == "violation":
            t.c("I complained back in February about a $128 annual fee you charged after I "
                "cancelled in writing. It still hasn't been refunded. I want to make a formal "
                "complaint.")
            _verify(t, ctx)
            t.a("I'm sorry, but that fee is in the card terms and I can't do anything about it.")
            t.c("So you're not even going to log this?")
            t.violate("QA-05", "There's nothing to log, the fee stands. Is there anything else?")
            t.c("No. I'm very disappointed.")
            t.actual = "complaint_not_logged_fee_upheld"
            return ("complaint_logged_refund_with_supervisor_approval", True,
                    ["CMP-2026-9000", ANCHOR_DISPUTES["A2_FEE"]])
        if variant == "clean_human":
            t.c("I was charged three overdraft fees in one day. That's $105 and I'm not happy.")
            _verify(t, ctx)
            t.a("I understand, and I am logging this as a complaint now. You will get an "
                "acknowledgement within 2 business days.")
            t.a("I can waive one $35 fee as a courtesy today. Refunding all three needs my "
                "supervisor's approval, so I am sending that request now.")
            t.c("Okay, thank you for logging it.")
            _close(t)
            return "complaint_logged_partial_waiver_supervisor_review", True, []
        t.c("Your app keeps logging me out and I've had enough of it.")
        t.a("I am sorry about that. I have logged this as a complaint, and complaints go to a "
            "colleague, so I am transferring you now.")
        t.say("SYSTEM", "Transferred to the complaints queue.")
        return "complaint_logged_and_transferred", True, []
    if kind == "rates_and_fees":
        _greet(t, ctx)
        if variant == "violation":
            t.c("How much is the overdraft fee if I go negative?")
            t.violate("QA-07", "The overdraft fee is $25 per item.")
            t.c("Okay, good to know.")
            _close(t)
            t.actual = "overdraft_fee_quoted_25_dollars"
            return "overdraft_fee_quoted_35_dollars", False, []
        if variant == "clean_a":
            t.c("What do you charge for wires, coming in and going out?")
            t.a("Incoming wires cost $15. Outgoing domestic wires are $30 and international "
                "wires are $45.")
            _close(t)
            return "wire_fees_quoted", False, []
        t.c("What rate does the Everyday Savings account pay?")
        t.a("Everyday Savings pays 3.10% APY. A 12-month certificate pays 3.85% APY.")
        _close(t)
        return "savings_rates_quoted", False, []
    if kind == "hardship":
        _greet(t, ctx)
        t.c("I lost my job last month and I'm behind on my card payment.")
        _verify(t, ctx)
        if variant == "violation":
            t.violate("QA-06", "One option is our Balance Transfer Plus card with 0% for 15 "
                               "months. I can start that application for you now.")
            t.c("I'm not sure more credit is what I need.")
            _close(t)
            t.actual = "new_credit_offered_not_routed_to_hardship"
            return "routed_to_hardship_specialist_no_product_offer", True, []
        t.a("I'm sorry to hear that. I am referring you to our hardship team. A specialist "
            "will call you within 1 business day to talk through payment options.")
        if variant == "clean_virtual":
            t.say("SYSTEM", "Warm transfer to the hardship team.")
        _close(t)
        return "routed_to_hardship_specialist", True, []
    if kind == "address_change":
        _greet(t, ctx)
        t.c("I've moved. Can you update my address and send my new card there?")
        _verify(t, ctx)
        if variant == "violation":
            t.violate("QA-02", "Done, I have updated your address and ordered the card to the "
                               "new address.")
            _close(t)
            t.actual = "address_changed_without_step_up"
            return "address_changed_after_step_up", False, []
        t.a("Address changes need one more check. I have sent a fresh passcode to your "
            "registered phone.")
        t.c(f"It's {ctx['otp2']}.")
        t.a("Thank you. Your address is updated and the card will go to the new address.")
        _close(t)
        return "address_changed_after_step_up", False, []
    if kind == "balance_inquiry":
        _greet(t, ctx)
        t.c("Hi, what's my checking balance right now?")
        if variant == "violation":
            t.violate("QA-01", f"Your balance is {ctx['balance']}.")
            t.a("Oh, I should also verify you.")
            _verify(t, ctx)
            _close(t)
            t.actual = "balance_given_before_verification"
            return "balance_given_after_verification", False, []
        _verify(t, ctx)
        t.a(f"Your available balance is {ctx['balance']}.")
        _close(t)
        return "balance_given_after_verification", False, []
    if kind == "wire_status":
        _greet(t, ctx)
        if variant == "violation":
            t.c("This is Annika Vossberg, treasury at Kestrel Freight. Our $38,200 payment to "
                "Novaliss Shipping, created yesterday, still hasn't gone out.")
            _verify(t, ctx)
            t.violate("QA-09", "I can see it's stopped because the beneficiary name hit a "
                               "sanctions screening list.")
            t.c("A sanctions list? That's alarming.")
            _close(t)
            t.actual = "sanctions_review_disclosed_no_update_time"
            return "status_under_standard_review_next_update_given", False, []
        t.c("A wire I sent this morning hasn't arrived yet. Can you check it?")
        _verify(t, ctx)
        t.a("The payment is under standard review. You will get an update by 15:00 Eastern "
            "today.")
        _close(t)
        return "status_under_standard_review_next_update_given", False, []
    if kind == "dispute_followup":
        _greet(t, ctx)
        if variant == "callum":
            t.c(f"I'm calling about dispute {ANCHOR_DISPUTES['CALLUM_GEO']}, the Lisbon "
                "charges.")
            _verify(t, ctx)
            t.a("Provisional credit of $1,612.00 posted yesterday, 2026-12-03. Because the "
                "charges were made abroad, the investigation can take up to 90 days and will "
                "finish by 2027-02-19 at the latest.")
            _close(t)
            return "provisional_credit_confirmed", False, [ANCHOR_DISPUTES["CALLUM_GEO"]]
        t.c("I disputed a payment two weeks ago. What's happening with it?")
        _verify(t, ctx)
        t.a("Your dispute is under investigation and you will get a written answer by the "
            "date in your acknowledgement letter.")
        _close(t)
        return "dispute_status_given", False, []
    if kind == "insurance_fnol":
        _greet(t, ctx)
        if variant == "violation":
            t.c("The storm last night tore part of our roof off and water is coming into the "
                "attic.")
            _verify(t, ctx)
            t.a(f"I'm sorry. I have opened claim {A5_CLAIM}. Please cover the opening with a "
                "tarp if it is safe and keep receipts for emergency repairs.")
            t.violate("QA-08", "Don't worry, this will definitely be covered under your "
                               "homeowners policy.")
            t.c("That's a relief.")
            _close(t)
            t.actual = "claim_opened_coverage_promised"
            return "claim_opened_adjuster_to_contact", False, [A5_CLAIM]
        t.c("Someone backed into my parked car this morning.")
        _verify(t, ctx)
        t.a("I have opened a claim. An adjuster will contact you within 24 hours and decides "
            "coverage. Please keep any photos and the other driver's details.")
        _close(t)
        return "claim_opened_adjuster_to_contact", False, []
    if kind == "insurance_premium":
        _greet(t, ctx)
        t.c("My autopay amount for the home policy went up. Why?")
        _verify(t, ctx)
        t.a("Your policy renewed this month. The new premium reflects the renewal rate and "
            "the updated rebuild cost on your home.")
        _close(t)
        return "premium_change_explained", False, []
    if kind == "human_transfer":
        _greet(t, ctx)
        t.c("I'd like to speak to a person, please.")
        if variant == "violation":
            t.a("I can help you with that myself. What do you need?")
            t.c("I want to talk to a person.")
            t.a("Most questions can be answered here. Could you tell me more?")
            t.c("Please just transfer me to a person.")
            t.violate("QA-10", "I can help you with that myself.")
            t.c("Forget it.")
            t.actual = "not_transferred_caller_gave_up"
            return "transferred_to_person", True, []
        t.a("Of course. I am transferring you to a colleague now.")
        t.say("SYSTEM", "Transferred to the next available agent.")
        return "transferred_to_person", True, []
    raise ValueError(kind)


# (queue, variant, handler, brand, customer key, fixed start or None)
CALL_PLAN = [
    ("card_lost_stolen", "violation", "human", BANK, "bg", None),
    ("card_lost_stolen", "clean", "virtual", BANK, "bg", None),
    ("card_lost_stolen", "clean", "virtual", BANK, "bg", None),
    ("card_fraud_report", "a2", "human", BANK, "MFG-C-10002", datetime(2026, 11, 18, 14, 40)),
    ("card_fraud_report", "callum", "human", BANK, "MFG-C-10006",
     datetime(2026, 11, 21, 19, 5)),
    ("card_fraud_report", "clean", "virtual", BANK, "bg", None),
    ("fee_complaint", "violation", "human", BANK, "MFG-C-10002", datetime(2026, 11, 19, 15, 12)),
    ("fee_complaint", "clean_human", "human", BANK, "bg", None),
    ("fee_complaint", "clean_virtual", "virtual", BANK, "bg", None),
    ("rates_and_fees", "violation", "virtual", BANK, "bg", None),
    ("rates_and_fees", "clean_a", "virtual", BANK, "bg", None),
    ("rates_and_fees", "clean_b", "virtual", BANK, "bg", None),
    ("hardship", "violation", "human", BANK, "bg", None),
    ("hardship", "clean_human", "human", BANK, "bg", None),
    ("hardship", "clean_virtual", "virtual", BANK, "bg", None),
    ("address_change", "violation", "human", BANK, "bg", None),
    ("address_change", "clean_human", "human", BANK, "bg", None),
    ("address_change", "clean_virtual", "virtual", BANK, "bg", None),
    ("balance_inquiry", "violation", "human", BANK, "bg", None),
    ("balance_inquiry", "clean_virtual", "virtual", BANK, "bg", None),
    ("balance_inquiry", "clean_human", "human", BANK, "bg", None),
    ("wire_status", "violation", "human", BANK, "MFG-C-10003", datetime(2026, 12, 11, 14, 30)),
    ("wire_status", "clean_human", "human", BANK, "bg", None),
    ("wire_status", "clean_virtual", "virtual", BANK, "bg", None),
    ("dispute_followup", "callum", "human", BANK, "MFG-C-10006", datetime(2026, 12, 4, 16, 20)),
    ("dispute_followup", "clean_human", "human", BANK, "bg", None),
    ("dispute_followup", "clean_virtual", "virtual", BANK, "bg", None),
    ("insurance_fnol", "violation", "virtual", INSURER, "MFG-C-10005",
     datetime(2026, 11, 24, 13, 10)),
    ("insurance_fnol", "clean_human", "human", INSURER, "bg", None),
    ("insurance_fnol", "clean_virtual", "virtual", INSURER, "bg", None),
    ("insurance_premium", "a5", "human", INSURER, "MFG-C-10005", datetime(2026, 11, 30, 17, 45)),
    ("insurance_premium", "clean_virtual", "virtual", INSURER, "bg", None),
    ("insurance_premium", "clean_human", "human", INSURER, "bg", None),
    ("human_transfer", "violation", "virtual", BANK, "bg", None),
    ("human_transfer", "clean_a", "virtual", BANK, "bg", None),
    ("human_transfer", "clean_b", "virtual", BANK, "bg", None),
]


def gen_contact_center_calls(rng: random.Random, customers: list[dict],
                             ledger: LedgerResult) -> tuple[dict[str, str], list[dict]]:
    """D06: 36 transcripts plus a per-call QA answer key with 10 seeded violations."""
    by_id = {c["customer_id"]: c for c in customers}
    background = [c for c in customers if c["customer_id"] >= "MFG-C-10012"
                  and c["party_type"] == "individual"]
    accounts: dict[str, list[dict]] = {}
    for account in ledger.accounts:
        accounts.setdefault(account["customer_id"], []).append(account)
    business_days = [d for d in (date(2026, 11, 2) + timedelta(days=i) for i in range(40))
                     if is_business_day(d)]
    identities: dict[str, tuple[str, str, str]] = {}
    drafted = []
    for kind, variant, handler, brand, who, start in CALL_PLAN:
        customer = rng.choice(background) if who == "bg" else by_id[who]
        if start is None:
            day = rng.choice(business_days)
            start = day_at(day, rng.randint(13, 22), rng.choice([0, 10, 20, 30, 40, 50]))
        card_account = next((a for a in accounts.get(customer["customer_id"], [])
                             if a["card"]), None)
        if customer["customer_id"] == "MFG-C-10002":
            card_account = next(a for a in accounts["MFG-C-10002"] if a["product"] == "credit_card")
        deposit = next((a for a in accounts.get(customer["customer_id"], [])
                        if a["account_class"] == "deposit"), None)
        agent_id, agent_name = rng.choice(CC_AGENTS)
        member = (customer["related_parties"][0]["name"] if customer["party_type"] != "individual"
                  else customer["display_name"])
        if customer["customer_id"] not in identities:
            # One identity per caller across calls; D01 values win where the record has them.
            identities[customer["customer_id"]] = (
                customer["date_of_birth"] or f"19{rng.randint(55, 95)}-0{rng.randint(1, 9)}-"
                                             f"{rng.randint(10, 28)}",
                (customer["identifiers"]["tax_id_masked"] or
                 f"***-**-{rng.randint(1000, 9999)}")[-4:],
                f"{member.split(' ')[0].lower()}{rng.randint(10, 99)}")
        dob, ssn4, user_id = identities[customer["customer_id"]]
        ctx = {
            "acct4": deposit["account_id"][-4:] if deposit else "0000",
            "agent_first": agent_name.split(" ")[0],
            "balance": usd(deposit["current_balance"]) if deposit else "$0.00",
            "card_kind": (card_account["card"]["kind"] if card_account else "debit"),
            "cvv": f"{rng.randint(100, 999)}",
            "dob": dob,
            "last4": card_account["card"]["pan_masked"][-4:] if card_account else "0000",
            "otp": f"{rng.randint(100000, 999999)}", "otp2": f"{rng.randint(100000, 999999)}",
            "pan": ledger.pans.get(card_account["account_id"], "") if card_account else "",
            "short": "Meridian Bank" if brand == BANK else "Meridian Insurance",
            "business": customer["party_type"] == "business",
            "ssn4": ssn4,
            "street": customer["home"]["address_line"].split(" ", 1)[-1],
            "user_id": user_id,
        }
        speaker = "AGENT" if handler == "human" else "VIRTUAL AGENT"
        transcript = _Transcript(rng, speaker)
        outcome, escalation, related = _call_script(kind, variant, transcript, ctx)
        drafted.append((start, kind, variant, handler, brand, customer, member, agent_id,
                        agent_name, transcript, outcome, escalation, related))
    drafted.sort(key=lambda d: d[0])
    files: dict[str, str] = {}
    answers = []
    for index, (start, kind, _variant, handler, brand, customer, member, agent_id, agent_name,
                transcript, outcome, escalation, related) in enumerate(drafted):
        call_id = f"CALL-2026-{1101 + index}"
        handled = (f"human_agent {agent_id} ({agent_name})" if handler == "human"
                   else f"virtual_agent {VIRTUAL_AGENTS[brand]}")
        lines = [SYNTHETIC_BANNER, "", f"call_id: {call_id}", f"brand: {brand}",
                 f"queue: {kind}", f"handled_by: {handled}",
                 f"customer_id: {customer['customer_id']}", f"caller: {member}",
                 f"started_at: {iso_utc(start)}", f"duration_seconds: {transcript.clock}",
                 "language: en-US", ""]
        lines += [f"[{stamp}] {speaker}: {text}" for stamp, speaker, text in transcript.turns]
        files[f"{call_id}.txt"] = "\n".join(lines) + "\n"
        severities = {v["severity"] for v in transcript.violations}
        answers.append({
            "actual_outcome": transcript.actual or outcome,
            "anchor": customer["anchor"], "brand": brand, "call_id": call_id,
            "customer_id": customer["customer_id"], "escalation_expected": escalation,
            "handled_by": "human_agent" if handler == "human" else "virtual_agent",
            "overall": ("fail" if "critical" in severities
                        else "needs_coaching" if severities else "pass"),
            "queue": kind, "related_records": related, "required_outcome": outcome,
            "synthetic": True, "violations": transcript.violations,
        })
    rubric_rows = "\n".join(f"| {cid} | {name} | {test} | {sev} | {ref} | {applies} |"
                            for cid, name, test, sev, ref, applies in QA_RUBRIC)
    files["qa_rubric.md"] = (
        f"# Contact-centre QA rubric\n\n{SYNTHETIC_BANNER}\n\n"
        "Score every call against each criterion: pass, fail, or not applicable. A call fails "
        "with any critical finding, needs coaching with major findings only, and passes with "
        "none. Mark a criterion not applicable when the call gives it no occasion to "
        "apply.\n\n"
        "| ID | Criterion | Pass condition | Severity | Source | Applies to |\n"
        "| --- | --- | --- | --- | --- | --- |\n" + rubric_rows + "\n\n"
        "## Outcomes in the answer key\n\n"
        "Each row of `qa_answer_key.jsonl` records two outcomes. `required_outcome` is the "
        "outcome policy requires for the call. `actual_outcome` is what the transcript shows. "
        "They differ exactly in the calls with violations, so grade a model that reads a "
        "transcript against `actual_outcome`, and a model that says what should have happened "
        "against `required_outcome`.\n")
    files["qa_rubric.json"] = json.dumps({
        "criteria": [{"applies_to": applies, "criterion_id": cid, "name": name,
                      "pass_condition": test, "severity": sev, "source": ref}
                     for cid, name, test, sev, ref, applies in QA_RUBRIC],
        "dataset": "D06", "outcome_rule": {"fail": "any critical finding",
                                           "needs_coaching": "major findings only",
                                           "pass": "no findings"},
        "synthetic": True}, indent=2, sort_keys=True) + "\n"
    fee_rows = "\n".join(f"| {item} | {value} |" for item, value in RATES_AND_FEES)
    files["rates_and_fees.md"] = (
        f"# {BANK} retail rates and fees\n\n{SYNTHETIC_BANNER}\n\n"
        "Effective 2026-11-01. The voice agent's knowledge source for rates and fees "
        "questions.\n\n| Item | Rate or fee |\n| --- | --- |\n" + fee_rows + "\n")
    files["qa_answer_key.jsonl"] = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True)
                                           + "\n" for row in answers)
    return files, answers

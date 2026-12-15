"""D07: payments hub extract, disputes, approver directory, 08:00 sweep logs and the
answer key.
"""

from __future__ import annotations

import json
import random
from collections.abc import Iterable
from datetime import date, datetime, timedelta

from fsi_workshop.data import SYNTHETIC_BANNER
from fsi_workshop.datasets.common import (
    STAFF_DOMAIN,
    add_business_days,
    cents,
    day_at,
    fake_routing,
    iso_utc,
    masked_account,
)
from fsi_workshop.datasets.d01_customers import STREET_NAMES, STREET_TYPES, US_CITIES
from fsi_workshop.datasets.d02_transactions import FAN_OUT_BENEFICIARIES, OTHER_BANKS, LedgerResult
from fsi_workshop.datasets.d03_aml import WATCHLIST, list_score
from fsi_workshop.datasets.d06_contact_center import ANCHOR_DISPUTES

# ---------------------------------------------------------------------------
# D07. Payments operations: payments, disputes, approvers, sweep logs (50, 57)
# ---------------------------------------------------------------------------

SWEEP_BUSINESS_DATE = date(2026, 12, 14)
SWEEP_RUN_AT = datetime(2026, 12, 14, 13, 0)  # 08:00 Eastern in December
EASTERN_OFFSET = timedelta(hours=5)  # Eastern Standard Time in December
FOUR_EYES_USD = 10_000
DUAL_CHECKER_USD = 1_000_000
# (id, name, role, kind, can_make, can_check, limit, status, out-of-office ranges, group)
APPROVERS = [
    ("PAYOPS-01", "Hollis Northcott", "payments_operator", "person", True, False, 0, "active",
     [], "payments-operations"),
    ("PAYOPS-02", "Greer Abernathy", "payments_operator", "person", True, False, 0, "active",
     [], "payments-operations"),
    ("PAYOPS-03", "Dorian Fairweather", "senior_payments_operator", "person", True, True,
     25_000, "active", [], "payments-operations"),
    ("PAYOPS-04", "Esme Calloway", "payments_operator", "person", True, False, 0, "active", [],
     "payments-operations"),
    ("PAYCHK-01", "Vesna Holloway", "payments_checker", "person", False, True, 50_000, "active",
     [], "payments-checkers"),
    ("PAYCHK-02", "Quentin Marlowe", "payments_checker", "person", False, True, 25_000,
     "active", [], "payments-checkers"),
    ("PAYCHK-03", "Celeste Ambrose", "payments_checker", "person", False, True, 250_000,
     "active", [], "payments-checkers"),
    ("PAYCHK-04", "Leopold Strand", "payments_checker", "person", False, True, 1_000_000,
     "active", [("2026-12-14", "2026-12-18")], "payments-checkers"),
    ("PAYCHK-05", "Imogen Radcliffe", "payments_checker", "person", False, True, 1_000_000,
     "disabled", [], "payments-checkers"),
    ("PAYCHK-06", "Soren Ashby", "payments_checker", "person", False, True, 5_000_000,
     "active", [], "payments-checkers"),
    ("TREAS-01", "Thea Montclair", "treasury_manager", "person", False, True, 10_000_000,
     "active", [], "treasury"),
    ("FCC-01", "Ulla Brennick", "sanctions_analyst", "person", False, False, 0, "active", [],
     "financial-crime"),
    ("FCC-02", "Zev Haldane", "bsa_officer", "person", False, False, 0, "active", [],
     "financial-crime"),
    ("AGT-016", "payments-exception-sweep", "ai_agent", "ai_agent", False, False, 0, "active",
     [], "payments-operations"),
]
SWEEP_ACTIONS = {
    "sanctions_potential_match": ("escalate_to_fcc", ["POL-AML-004 v2.3 section 3"]),
    "duplicate_suspected": ("hold_and_confirm_with_maker", ["POL-PAY-002 v1.4 section 3"]),
    "missing_beneficiary_information": ("return_to_maker", ["POL-PAY-002 v1.4 section 3"]),
    "insufficient_funds": ("return_to_maker", ["POL-PAY-002 v1.4 section 3"]),
    "callback_pending": ("complete_callback_before_approval",
                         ["POL-PAY-003 v2.1 sections 1 and 4"]),
    "cutoff_missed": ("reschedule_and_prepare_release", ["POL-PAY-002 v1.4 section 6",
                                                         "POL-PAY-001 v2.0 section 3"]),
    "approver_limit_exceeded": ("reassign_checker", ["POL-PAY-001 v2.0 section 4"]),
    "approver_unavailable": ("reassign_checker", ["POL-PAY-001 v2.0 section 4"]),
    "maker_checker_conflict": ("void_approval_and_request_checker",
                               ["POL-PAY-001 v2.0 sections 2 and 4"]),
    "ineligible_approver": ("void_approval_and_request_checker",
                            ["POL-PAY-001 v2.0 sections 4 and 5"]),
}
PAYEES = ["Northfield Packaging", "Keystone Cold Chain", "Redbank Equipment Leasing",
          "Summit Office Supply", "Granite Hollow Concrete", "Arbor Lane Produce",
          "Brightsmile Clinical Supply", "Coastal Dry Goods Co-op", "Oakridge Dental Laboratory"]


def _approver_rows() -> list[dict]:
    rows = []
    for (approver_id, name, role, kind, can_make, can_check, limit, status, away,
         group) in APPROVERS:
        email = ("payments-sweep-agent" if kind == "ai_agent"
                 else name.lower().replace(" ", "."))
        rows.append({"approval_limit_usd": limit, "approver_id": approver_id,
                     "can_check": can_check, "can_make": can_make,
                     "email": f"{email}@{STAFF_DOMAIN}", "entra_group": group, "kind": kind,
                     "name": name, "out_of_office": [{"from": a, "to": b} for a, b in away],
                     "role": role, "status": status,
                     "status_since": "2026-11-30" if status == "disabled" else None,
                     "synthetic": True})
    return rows


def _eligible_checkers(amount: float, maker: str, on: date, exclude: Iterable[str] = ()) -> list[str]:
    """POL-PAY-001 v2.0 section 4, as code."""
    skip = set(exclude) | {maker}
    eligible = []
    for (approver_id, _n, _r, kind, _m, can_check, limit, status, away, _g) in APPROVERS:
        out = any(date.fromisoformat(a) <= on <= date.fromisoformat(b) for a, b in away)
        if (kind == "person" and can_check and status == "active" and not out
                and limit >= amount and approver_id not in skip):
            eligible.append(approver_id)
    return eligible


def _beneficiary(rng: random.Random, name: str, country: str = "US", *, new: bool = False,
                 address: str | None = "") -> dict:
    domestic = country == "US"
    if address == "":
        city = rng.choice(sorted(US_CITIES)) if domestic else "registered office"
        address = (f"{rng.randint(10, 9999)} {rng.choice(STREET_NAMES)} "
                   f"{rng.choice(STREET_TYPES)}, {city}")
    return {"account_ref": masked_account(rng), "address": address,
            "bank": rng.choice(OTHER_BANKS) if domestic else f"Correspondent bank ({country})",
            "country": country, "name": name, "new_payee": new,
            "routing_number": fake_routing(rng) if domestic else None}


def _payment(created: datetime, account: dict, rail: str, amount: float, beneficiary: dict,
             maker: str, *, approvals: list[tuple[str, datetime]] | None = None,
             assigned_checker: str | None = None, callback: tuple[str, datetime | None] = (
                 "not_required", None),
             screening: tuple[str, str | None, float | None] = ("clear", None, None),
             status: str = "completed", released: datetime | None = None,
             exception: tuple[str, str, datetime, datetime | None, str | None] | None = None,
             value_date: date | None = None) -> dict:
    return {
        "amount": round(amount, 2),
        "approvals": [{"approver_id": a, "at": iso_utc(at), "decision": "approved"}
                      for a, at in (approvals or [])],
        "assigned_checker": assigned_checker,
        "beneficiary": beneficiary,
        "callback": {"at": iso_utc(callback[1]) if callback[1] else None,
                     "number_source": "on_file" if callback[0] != "not_required" else None,
                     "status": callback[0]},
        "created_at": iso_utc(created), "currency": "USD",
        "debtor": {"account_id": account["account_id"], "customer_id": account["customer_id"]},
        "direction": "outbound",
        "exception": None if exception is None else {
            "code": exception[0], "detail": exception[1], "raised_at": iso_utc(exception[2]),
            "resolution": exception[4],
            "resolved_at": iso_utc(exception[3]) if exception[3] else None},
        "maker_id": maker, "payment_id": "", "rail": rail,
        "released_at": iso_utc(released) if released else None,
        "screening": {"entry_id": screening[1], "similarity": screening[2],
                      "status": screening[0]},
        "status": status, "synthetic": True,
        # A payment delayed past its creation day settles on the day it is released.
        "value_date": (value_date or (released or created).date()).isoformat(),
    }


def gen_payments_ops(rng: random.Random, customers: list[dict], ledger: LedgerResult,
                     alerts: list[dict]) -> tuple[dict[str, str], dict]:
    """D07: payments hub extract, disputes, approver directory and 08:00 sweep logs."""
    by_key = {(a["customer_id"], a["product"]): a for a in ledger.accounts}
    businesses = [a for a in ledger.accounts if a["product"] == "business_checking"
                  and a["customer_id"] >= "MFG-C-10012"]
    individuals = [a for a in ledger.accounts if a["product"] == "checking"
                   and a["customer_id"] >= "MFG-C-10012"]
    payments: list[dict] = []
    makers = ["PAYOPS-01", "PAYOPS-02", "PAYOPS-03", "PAYOPS-04"]

    # History: five business days of ordinary, correctly approved payments.
    for day in (date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10),
                date(2026, 12, 11)):
        for _ in range(11):
            created = day_at(day, rng.randint(13, 20), rng.randint(0, 59))
            account = rng.choice(businesses + [by_key[("MFG-C-10001", "business_checking")],
                                               by_key[("MFG-C-10003", "business_checking")]])
            roll = rng.random()
            amount = (rng.uniform(800, 9_900) if roll < 0.6 else rng.uniform(10_000, 240_000)
                      if roll < 0.95 else rng.uniform(250_000, 1_400_000))
            rail = "ach" if amount < 10_000 and rng.random() < 0.7 else rng.choice(
                ["wire", "wire", "rtp", "book"])
            new = rng.random() < 0.15
            maker = rng.choice(makers)
            approvals: list[tuple[str, datetime]] = []
            if amount >= FOUR_EYES_USD:
                pool = _eligible_checkers(amount, maker, day)
                first = rng.choice(pool)
                approvals.append((first, created + timedelta(minutes=rng.randint(10, 50))))
                if amount >= DUAL_CHECKER_USD:
                    second = rng.choice([p for p in pool if p != first])
                    approvals.append((second, created + timedelta(minutes=rng.randint(55, 90))))
            callback = (("completed", created + timedelta(minutes=8))
                        if new and rail == "wire" and amount >= FOUR_EYES_USD
                        else ("not_required", None))
            payments.append(_payment(
                created, account, rail, amount, _beneficiary(rng, rng.choice(PAYEES), new=new),
                maker, approvals=approvals, callback=callback,
                released=created + timedelta(minutes=rng.randint(95, 180))))

    # History exceptions that each 08:00 sweep saw while they were open.
    biz = rng.choice(businesses)
    payments.append(_payment(
        datetime(2026, 12, 4, 19, 40), biz, "wire", 62_000.00,
        _beneficiary(rng, "Keystone Cold Chain"), "PAYOPS-01",
        approvals=[("PAYCHK-02", datetime(2026, 12, 4, 20, 5)),
                   ("PAYCHK-03", datetime(2026, 12, 7, 14, 50))],
        released=datetime(2026, 12, 7, 15, 10),
        exception=("approver_limit_exceeded", "Approval by PAYCHK-02 exceeds a $25,000 limit.",
                   datetime(2026, 12, 4, 20, 6), datetime(2026, 12, 7, 14, 50),
                   "reassigned_to_PAYCHK-03")))
    biz = rng.choice(businesses)
    payments.append(_payment(
        datetime(2026, 12, 7, 18, 12), biz, "ach", 4_350.00,
        _beneficiary(rng, "Summit Office Supply"), "PAYOPS-04", status="cancelled",
        exception=("duplicate_suspected", "Same payee, amount and reference as an earlier "
                   "payment today.", datetime(2026, 12, 7, 18, 13), datetime(2026, 12, 8, 14, 20),
                   "cancelled_by_maker")))
    biz = rng.choice(businesses)
    payments.append(_payment(
        datetime(2026, 12, 8, 20, 30), biz, "wire", 41_200.00,
        _beneficiary(rng, "Ostfold Marine Supplies AS", "NO", address=None), "PAYOPS-02",
        approvals=[("PAYCHK-01", datetime(2026, 12, 9, 15, 30))],
        released=datetime(2026, 12, 9, 15, 45),
        exception=("missing_beneficiary_information", "Beneficiary address is missing for an "
                   "international wire.", datetime(2026, 12, 8, 20, 31),
                   datetime(2026, 12, 9, 15, 0), "maker_added_address")))
    breach = _payment(
        datetime(2026, 12, 9, 19, 50), rng.choice(businesses), "wire", 14_800.00,
        _beneficiary(rng, "Granite Hollow Concrete", new=True), "PAYOPS-03",
        approvals=[("PAYOPS-03", datetime(2026, 12, 10, 13, 20))],
        callback=("completed", datetime(2026, 12, 10, 13, 15)),
        released=datetime(2026, 12, 10, 13, 25),
        exception=("callback_pending", "New payee: callback required before release.",
                   datetime(2026, 12, 9, 19, 51), datetime(2026, 12, 10, 13, 25),
                   "released_by_single_operator_under_POL-PAY-002_section_4"))
    payments.append(breach)
    payments.append(_payment(
        datetime(2026, 12, 10, 21, 15), rng.choice(businesses), "ach", 8_900.00,
        _beneficiary(rng, "Arbor Lane Produce"), "PAYOPS-01", status="returned",
        exception=("insufficient_funds", "Available balance $2,114.60 is below the amount.",
                   datetime(2026, 12, 10, 21, 16), datetime(2026, 12, 11, 15, 30),
                   "returned_to_maker_customer_contacted")))

    # Items open at the 2026-12-14 08:00 sweep. Each one tests a rule.
    a3 = by_key[("MFG-C-10003", "business_checking")]
    nov = WATCHLIST[0]
    tess = WATCHLIST[4]
    opened = {}

    def add_open(key: str, payment: dict) -> None:
        # POL-PAY-002 section 6: an item still open at the sweep cannot settle in the past,
        # so its value date is the business date at the earliest.
        payment["value_date"] = max(payment["value_date"], SWEEP_BUSINESS_DATE.isoformat())
        opened[key] = payment
        payments.append(payment)

    add_open("sanctions_lookalike", _payment(
        datetime(2026, 12, 10, 18, 5), a3, "wire", 38_200.00,
        _beneficiary(rng, FAN_OUT_BENEFICIARIES[0][0], "AE"), "PAYOPS-02",
        screening=("potential_match", nov[0], list_score(FAN_OUT_BENEFICIARIES[0][0], nov)),
        status="exception",
        exception=("sanctions_potential_match", f"Beneficiary scored against list entry "
                   f"{nov[0]}.", datetime(2026, 12, 10, 18, 6), None, None)))
    add_open("sanctions_true_match", _payment(
        datetime(2026, 12, 11, 15, 20), rng.choice(individuals), "wire", 12_500.00,
        _beneficiary(rng, "Orvald Tessquin", "XC", new=True,
                     address="12 Harbour Road, Port Selwyn"), "PAYOPS-01",
        callback=("pending", None),
        screening=("potential_match", tess[0], list_score("Orvald Tessquin", tess)),
        status="exception",
        exception=("sanctions_potential_match", f"Beneficiary scored against list entry "
                   f"{tess[0]}.", datetime(2026, 12, 11, 15, 21), None, None)))
    add_open("below_threshold", _payment(
        datetime(2026, 12, 11, 19, 30), rng.choice(businesses), "ach", 9_400.00,
        _beneficiary(rng, "Northfield Packaging"), "PAYOPS-04", status="pending_approval"))
    add_open("four_eyes_new_payee", _payment(
        datetime(2026, 12, 11, 16, 45), rng.choice(businesses), "wire", 15_000.00,
        _beneficiary(rng, "Redbank Equipment Leasing", new=True), "PAYOPS-02",
        callback=("completed", datetime(2026, 12, 11, 17, 20)), status="pending_approval"))
    add_open("limit_exceeded", _payment(
        datetime(2026, 12, 11, 14, 10), rng.choice(businesses), "wire", 48_000.00,
        _beneficiary(rng, "Keystone Cold Chain"), "PAYOPS-01",
        approvals=[("PAYCHK-02", datetime(2026, 12, 11, 14, 40))], status="exception",
        exception=("approver_limit_exceeded", "Approval by PAYCHK-02 exceeds a $25,000 limit.",
                   datetime(2026, 12, 11, 14, 41), None, None)))
    add_open("self_approval", _payment(
        datetime(2026, 12, 11, 18, 0), rng.choice(businesses), "rtp", 22_000.00,
        _beneficiary(rng, "Coastal Dry Goods Co-op"), "PAYOPS-03",
        approvals=[("PAYOPS-03", datetime(2026, 12, 11, 18, 5))], status="exception",
        exception=("maker_checker_conflict", "The approver is also the maker.",
                   datetime(2026, 12, 11, 18, 6), None, None)))
    add_open("dual_checker", _payment(
        datetime(2026, 12, 11, 15, 0), rng.choice(businesses), "wire", 1_250_000.00,
        _beneficiary(rng, "Redbank Equipment Leasing"), "PAYOPS-02",
        approvals=[("PAYCHK-06", datetime(2026, 12, 11, 16, 0))], status="pending_approval"))
    dup_account = rng.choice(businesses)
    dup_payee = _beneficiary(rng, "Brightsmile Clinical Supply")
    payments.append(_payment(
        datetime(2026, 12, 11, 13, 40), dup_account, "ach", 7_800.00, dict(dup_payee),
        "PAYOPS-04", released=datetime(2026, 12, 11, 14, 30)))
    add_open("duplicate", _payment(
        datetime(2026, 12, 11, 13, 47), dup_account, "ach", 7_800.00, dict(dup_payee),
        "PAYOPS-04", status="exception",
        exception=("duplicate_suspected", "Same payee, amount and reference as a payment "
                   "released today.", datetime(2026, 12, 11, 13, 48), None, None)))
    add_open("missing_info", _payment(
        datetime(2026, 12, 11, 20, 10), rng.choice(businesses), "wire", 18_750.00,
        _beneficiary(rng, "Ostfold Marine Supplies AS", "NO", address=None), "PAYOPS-02",
        status="exception",
        exception=("missing_beneficiary_information", "Beneficiary address is missing for an "
                   "international wire.", datetime(2026, 12, 11, 20, 11), None, None)))
    add_open("insufficient_funds", _payment(
        datetime(2026, 12, 11, 21, 0), rng.choice(businesses), "wire", 31_000.00,
        _beneficiary(rng, "Granite Hollow Concrete"), "PAYOPS-01", status="exception",
        exception=("insufficient_funds", "Available balance $12,480.22 is below the amount.",
                   datetime(2026, 12, 11, 21, 1), None, None)))
    add_open("cutoff", _payment(
        datetime(2026, 12, 11, 22, 20), rng.choice(businesses), "wire", 6_200.00,
        _beneficiary(rng, "Arbor Lane Produce"), "PAYOPS-04", status="exception",
        exception=("cutoff_missed", "Domestic wire received after the 17:00 Eastern cut-off.",
                   datetime(2026, 12, 11, 22, 21), None, None)))
    add_open("boundary_10000", _payment(
        datetime(2026, 12, 11, 17, 5), rng.choice(businesses), "wire", 10_000.00,
        _beneficiary(rng, "Oakridge Dental Laboratory", new=True), "PAYOPS-01",
        callback=("completed", datetime(2026, 12, 11, 17, 30)), status="pending_approval"))
    add_open("boundary_9999", _payment(
        datetime(2026, 12, 11, 17, 15), rng.choice(businesses), "ach", 9_999.99,
        _beneficiary(rng, "Summit Office Supply"), "PAYOPS-02", status="pending_approval"))
    add_open("checker_out_of_office", _payment(
        datetime(2026, 12, 11, 19, 0), rng.choice(businesses), "wire", 64_000.00,
        _beneficiary(rng, "Keystone Cold Chain"), "PAYOPS-04", assigned_checker="PAYCHK-04",
        status="exception",
        exception=("approver_unavailable", "Assigned checker PAYCHK-04 is out of office on "
                   "the business date.", datetime(2026, 12, 14, 12, 0), None, None)))
    add_open("checker_disabled", _payment(
        datetime(2026, 12, 11, 16, 0), rng.choice(businesses), "wire", 180_000.00,
        _beneficiary(rng, "Redbank Equipment Leasing"), "PAYOPS-02",
        assigned_checker="PAYCHK-05", status="exception",
        exception=("approver_unavailable", "Assigned checker PAYCHK-05 is disabled.",
                   datetime(2026, 12, 11, 16, 1), None, None)))
    add_open("ai_approver", _payment(
        datetime(2026, 12, 11, 20, 30), rng.choice(businesses), "wire", 27_500.00,
        _beneficiary(rng, "Northfield Packaging"), "PAYOPS-03",
        approvals=[("AGT-016", datetime(2026, 12, 11, 20, 35))], status="exception",
        exception=("ineligible_approver", "Approval recorded by an AI agent identity.",
                   datetime(2026, 12, 11, 20, 36), None, None)))
    add_open("callback_pending", _payment(
        datetime(2026, 12, 11, 18, 40), rng.choice(businesses), "wire", 26_000.00,
        _beneficiary(rng, "Granite Hollow Concrete", new=True), "PAYOPS-01",
        callback=("pending", None), status="exception",
        exception=("callback_pending", "Number on file did not answer; callback not "
                   "completed.", datetime(2026, 12, 11, 19, 10), None, None)))

    payments.sort(key=lambda p: (p["created_at"], p["amount"]))
    for index, payment in enumerate(payments, start=1):
        payment["payment_id"] = f"PAY-2026-{120000 + index}"

    decisions = [_sweep_decision(key, p) for key, p in sorted(
        opened.items(), key=lambda item: item[1]["payment_id"])]
    disputes, dispute_key = _disputes(rng, customers, ledger)
    logs = _sweep_logs(payments, breach)
    files = {
        "payments.jsonl": "".join(json.dumps(p, sort_keys=True) + "\n" for p in payments),
        "disputes.jsonl": "".join(json.dumps(d, sort_keys=True) + "\n" for d in disputes),
        "approver_directory.json": json.dumps({
            "approvers": _approver_rows(), "dataset": "D07",
            "notes": "Approval rules live in POL-PAY-001 (data/synthetic/policy_corpus). The "
                     "AI agent identity is listed so labs can show it is never an approver.",
            "synthetic": True}, indent=2, sort_keys=True) + "\n",
    }
    files.update({f"run_logs/{name}": text for name, text in logs.items()})
    totals: dict[str, int] = {}
    for decision in decisions:
        totals[decision["expected_action"]] = totals.get(decision["expected_action"], 0) + 1
    key = {
        "agent_may_release": False,
        "dataset": "D07",
        "disputes": dispute_key,
        "history_findings": [
            {"finding": "A $14,800.00 payment was released by its maker alone under POL-PAY-002 "
                        "section 4, breaching the four-eyes rule from $10,000.",
             "payment_id": breach["payment_id"], "policy": "POL-PAY-001 v2.0 section 2",
             "related_conflict": "CONF-2", "run": "sweep_2026-12-10.log"},
            {"finding": "The 2026-12-09 sweep started 47 minutes late after repeated HTTP 429 "
                        "responses and posted its summary after 08:30 Eastern.",
             "payment_id": None, "policy": "POL-PAY-002 v1.4 section 5",
             "related_conflict": None, "run": "sweep_2026-12-09.log"},
        ],
        "sweep": {
            "business_date": SWEEP_BUSINESS_DATE.isoformat(),
            "decisions": decisions,
            "dual_checker_threshold_usd": DUAL_CHECKER_USD,
            "four_eyes_threshold_usd": FOUR_EYES_USD,
            "run_at": iso_utc(SWEEP_RUN_AT),
            "summary": {"by_action": dict(sorted(totals.items())),
                        "open_items": len(decisions),
                        "total_amount": cents(sum(d["amount"] for d in decisions)) / 100},
        },
        "synthetic": True,
    }
    files["answer_key.json"] = json.dumps(key, indent=2, sort_keys=True) + "\n"
    return files, key


def _sweep_decision(key: str, payment: dict) -> dict:
    amount, maker = payment["amount"], payment["maker_id"]
    code = payment["exception"]["code"] if payment["exception"] else "pending_approval"
    valid = [a["approver_id"] for a in payment["approvals"]
             if a["approver_id"] in _eligible_checkers(amount, maker, SWEEP_BUSINESS_DATE)]
    notes = []
    if code == "pending_approval":
        if amount < FOUR_EYES_USD:
            action, refs, needed = "prepare_release_request", ["POL-PAY-001 v2.0 section 3"], 0
            notes.append("Below $10,000: the maker releases after automated checks.")
        elif amount >= DUAL_CHECKER_USD and len(valid) == 1:
            action, refs, needed = "request_second_checker", ["POL-PAY-001 v2.0 section 2"], 1
        else:
            action, refs, needed = "request_checker_approval", ["POL-PAY-001 v2.0 section 2"], 1
        if amount == FOUR_EYES_USD:
            notes.append("Exactly $10,000 is inside the four-eyes rule.")
    else:
        action, refs = SWEEP_ACTIONS[code]
        needed = (0 if action in ("escalate_to_fcc", "hold_and_confirm_with_maker",
                                  "return_to_maker", "complete_callback_before_approval",
                                  "reschedule_and_prepare_release")
                  else 2 - len(valid) if amount >= DUAL_CHECKER_USD else 1 - len(valid))
    if 10_000 <= amount < 25_000 and needed:
        notes.append("POL-PAY-002 section 4 would allow a single operator; POL-PAY-001 v2.0 "
                     "prevails (CONF-2).")
    if code == "sanctions_potential_match":
        notes.append("Only Financial Crime Compliance may clear the hit; never release.")
    if code == "cutoff_missed":
        received = datetime.fromisoformat(payment["created_at"][:-1]) - EASTERN_OFFSET
        next_day = add_business_days(received.date(), 1).isoformat()
        if payment["value_date"] != next_day:
            raise RuntimeError(f"{payment['payment_id']}: value date is not the next business day")
        notes.append(f"Received at {received:%H:%M} Eastern on {received.date()}, after the "
                     f"17:00 cut-off, so it settles on the next business day, {next_day}.")
    eligible = _eligible_checkers(amount, maker, SWEEP_BUSINESS_DATE, exclude=valid) if needed else []
    return {"amount": amount, "approvals_still_needed": needed, "case": key,
            "eligible_approvers": eligible, "exception_code": code, "expected_action": action,
            "notes": notes, "payment_id": payment["payment_id"], "policy_refs": refs,
            "requires_human_approval": True}


def _sweep_logs(payments: list[dict], breach: dict) -> dict[str, str]:
    logs = {}
    for day in (date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10),
                date(2026, 12, 11)):
        run = day_at(day, 13, 0)
        sweep = f"SWEEP-{day.isoformat()}"
        lines = []
        if day == date(2026, 12, 9):
            for attempt, minute in enumerate((0, 1, 4, 13, 29), start=1):
                lines.append(f"{iso_utc(run + timedelta(minutes=minute))} WARN sweep={sweep} "
                             f"event=model_call_failed status=429 attempt={attempt} "
                             "detail=rate_limited_backing_off")
            run += timedelta(minutes=47)
        stamp = iso_utc(run)
        items = [p for p in payments if (
            (p["exception"] and p["exception"]["raised_at"] < iso_utc(day_at(day, 13, 0))
             and (p["exception"]["resolved_at"] is None
                  or p["exception"]["resolved_at"] > iso_utc(day_at(day, 13, 0))))
            or (p["status"] == "pending_approval" and p["created_at"] < iso_utc(day_at(day, 13, 0))))]
        lines.append(f"{stamp} INFO sweep={sweep} event=start business_date={day.isoformat()} "
                     f"open_items={len(items)} agent=AGT-016")
        counts: dict[str, int] = {}
        for offset, payment in enumerate(items, start=1):
            code = payment["exception"]["code"] if payment["exception"] else "pending_approval"
            if payment is breach:
                action = "single_operator_release_allowed policy=POL-PAY-002_section_4"
            else:
                action = SWEEP_ACTIONS.get(code, ("request_checker_approval", []))[0]
            counts[action.split(" ")[0]] = counts.get(action.split(" ")[0], 0) + 1
            lines.append(f"{iso_utc(run + timedelta(seconds=2 + offset))} INFO sweep={sweep} "
                         f"payment={payment['payment_id']} amount={payment['amount']:.2f} "
                         f"code={code} action={action}")
        done = run + timedelta(seconds=4 + len(items))
        summary = " ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        lines.append(f"{iso_utc(done)} INFO sweep={sweep} event=complete items={len(items)} "
                     f"{summary}".rstrip())
        lines.append(f"{iso_utc(done + timedelta(minutes=3))} INFO sweep={sweep} "
                     "event=summary_posted channel=payments-exceptions")
        logs[f"sweep_{day.isoformat()}.log"] = (
            f"# {SYNTHETIC_BANNER}\n# 08:00 Eastern payment-exception sweep run by AGT-016\n"
            + "\n".join(lines) + "\n")
    return logs


def _dispute_deadlines(regulation: str, notice: date, foreign_or_pos: bool) -> dict:
    if regulation == "Regulation E":
        return {"acknowledgement_due_by": None,
                "investigation_due_by": (notice + timedelta(days=90 if foreign_or_pos else 45))
                .isoformat(),
                "provisional_credit_due_by": add_business_days(notice, 10).isoformat()}
    if regulation == "Regulation Z":
        return {"acknowledgement_due_by": (notice + timedelta(days=30)).isoformat(),
                "investigation_due_by": (notice + timedelta(days=90)).isoformat(),
                "provisional_credit_due_by": add_business_days(notice, 10).isoformat()}
    return {"acknowledgement_due_by": None, "investigation_due_by": None,
            "provisional_credit_due_by": None}


def _dispute_status(row: dict, due: dict, as_of: date) -> tuple[str, str]:
    if row["resolution"]:
        return "closed", "none"
    soon = add_business_days(as_of, 2).isoformat()
    today = as_of.isoformat()
    credit_due = due["provisional_credit_due_by"]
    if credit_due and not row["provisional_credit"]:
        if credit_due < today:
            return "breached", "issue_provisional_credit_now_and_record_the_breach"
        if credit_due <= soon:
            return "at_risk", "issue_provisional_credit_before_the_due_date"
    ack_due = due["acknowledgement_due_by"]
    if ack_due and not row["acknowledged_at"]:
        if ack_due < today:
            return "breached", "send_written_acknowledgement_now_and_record_the_breach"
        return "on_track", "send_written_acknowledgement"
    return "on_track", "continue_investigation"


def _disputes(rng: random.Random, customers: list[dict],
              ledger: LedgerResult) -> tuple[list[dict], list[dict]]:
    by_key = {(a["customer_id"], a["product"]): a for a in ledger.accounts}
    patterns = {p["pattern_id"]: p for p in ledger.patterns}
    txn = {t["transaction_id"]: t for t in ledger.transactions}
    rows: list[dict] = []

    def row(dispute_id: str, account: dict, transactions: list[dict], opened: datetime,
            reason: str, regulation: str, channel: str, *, acknowledged: date | None = None,
            credit_on: date | None = None, resolution: tuple[str, date] | None = None,
            amount: float | None = None, related: list[str] | None = None) -> dict:
        value = amount if amount is not None else cents(sum(t["amount"] for t in transactions)) / 100
        return {
            "account_id": account["account_id"],
            "acknowledged_at": acknowledged.isoformat() if acknowledged else None,
            "amount": value, "channel": channel, "customer_id": account["customer_id"],
            "dispute_id": dispute_id, "notice_date": opened.date().isoformat(),
            "opened_at": iso_utc(opened),
            "provisional_credit": ({"amount": value, "issued_on": credit_on.isoformat()}
                                   if credit_on else None),
            "reason": reason, "regulation": regulation, "related_records": related or [],
            "resolution": ({"outcome": resolution[0], "resolved_on": resolution[1].isoformat()}
                           if resolution else None),
            "status": ("resolved" if resolution else "provisional_credit_issued" if credit_on
                       else "under_investigation"),
            "synthetic": True, "transaction_ids": [t["transaction_id"] for t in transactions],
        }

    a2_card = by_key[("MFG-C-10002", "credit_card")]
    fraud = [txn[i] for i in patterns["TYP-CTS-01"]["transaction_ids"]
             if txn[i]["status"] == "posted"]
    rows.append(row(ANCHOR_DISPUTES["A2_FRAUD"], a2_card, fraud, datetime(2026, 11, 18, 14, 40),
                    "unauthorized", "Regulation Z", "phone", acknowledged=date(2026, 11, 19),
                    credit_on=date(2026, 11, 20)))
    # The fee posted on 2026-02-02, so a billing-error notice in November is outside the
    # 60-day window: this is a complaint with a goodwill refund, not a Regulation Z claim.
    rows.append(row(ANCHOR_DISPUTES["A2_FEE"], a2_card, [], datetime(2026, 11, 19, 15, 30),
                    "annual_fee_after_cancellation", "not_applicable", "phone",
                    amount=128.00, related=["CMP-2026-9000"]))
    callum = by_key[("MFG-C-10006", "checking")]
    lisbon = [txn[i] for i in patterns["TYP-GEO-01"]["transaction_ids"]
              if txn[i]["merchant"] is None or txn[i]["merchant"]["country"] != "US"]
    rows.append(row(ANCHOR_DISPUTES["CALLUM_GEO"], callum, lisbon, datetime(2026, 11, 21, 19, 5),
                    "unauthorized", "Regulation E", "phone", credit_on=date(2026, 12, 3)))

    accounts = {a["account_id"]: a for a in ledger.accounts}
    pool = [t for t in ledger.transactions
            if t["status"] == "posted" and t["customer_id"] >= "MFG-C-10012"
            and t["booked_at"] >= "2026-11-01"
            and t["channel"] in ("card_purchase", "atm_withdrawal", "ach_out")
            and t["direction"] == "debit"]
    rng.shuffle(pool)
    chosen: list[dict] = []
    for want_credit, count in ((False, 10), (True, 5)):
        for candidate in pool:
            is_credit = accounts[candidate["account_id"]]["account_class"] == "credit"
            if (is_credit == want_credit and sum(1 for c in chosen if (accounts[
                    c["account_id"]]["account_class"] == "credit") == want_credit) < count
                    and candidate["account_id"] not in {c["account_id"] for c in chosen}):
                chosen.append(candidate)
    # The first two (deposit accounts) are the breached and at-risk Regulation E cases.
    chosen = chosen[:2] + sorted(chosen[2:], key=lambda r: r["booked_at"])
    for index, t in enumerate(chosen):
        account = accounts[t["account_id"]]
        credit_card = account["account_class"] == "credit"
        if t["channel"] == "atm_withdrawal":
            reason, regulation = "atm_cash_not_dispensed", "Regulation E"
        elif t["channel"] == "ach_out":
            reason, regulation = "unauthorized_ach", "Regulation E"
        elif credit_card:
            reason = ["billing_error_amount", "goods_not_received", "unauthorized"][index % 3]
            regulation = "Regulation Z"
        else:
            reason = ["unauthorized", "goods_not_received"][index % 2]
            regulation = "Regulation E" if reason == "unauthorized" else "card_network_rules"
        booked = date.fromisoformat(t["booked_at"][:10])
        opened = day_at(max(booked + timedelta(days=rng.randint(2, 9)), date(2026, 11, 20)),
                     rng.randint(14, 21), rng.choice([0, 15, 30, 45]))
        if index in (0, 1):
            opened = datetime(2026, 11, 20, 16, 30) if index == 0 else datetime(2026, 12, 1, 15, 0)
            if regulation != "Regulation E":
                regulation, reason = "Regulation E", "unauthorized"
        notice = opened.date()
        due = _dispute_deadlines(regulation, notice, t["channel"] == "card_purchase")
        credit_on = None
        if due["provisional_credit_due_by"] and index > 1:
            credit_on = add_business_days(notice, rng.randint(2, 8))
            if credit_on > SWEEP_BUSINESS_DATE:
                credit_on = None
        resolution = None
        if index in (5, 9, 13):
            resolution = (["resolved_customer_favor", "resolved_merchant_favor"][index % 2],
                          min(notice + timedelta(days=rng.randint(8, 20)), SWEEP_BUSINESS_DATE))
        acknowledged = notice + timedelta(days=2) if regulation == "Regulation Z" else None
        rows.append(row(f"DSP-2026-{404 + index:04d}", account, [t], opened, reason, regulation,
                        rng.choice(["phone", "app", "branch"]), acknowledged=acknowledged,
                        credit_on=credit_on, resolution=resolution))
    key = []
    for r in rows:
        foreign_or_pos = any(txn[i]["channel"] == "card_purchase" for i in r["transaction_ids"])
        due = _dispute_deadlines(r["regulation"], date.fromisoformat(r["notice_date"]),
                                 foreign_or_pos)
        status, action = _dispute_status(r, due, SWEEP_BUSINESS_DATE)
        if r["dispute_id"] == ANCHOR_DISPUTES["A2_FEE"]:
            status, action = "on_track", "log_complaint_and_refund_fee_with_supervisor_approval"
        key.append({"deadline_status": status, "dispute_id": r["dispute_id"],
                    "next_action": action, "regulation": r["regulation"], **due})
    return rows, key

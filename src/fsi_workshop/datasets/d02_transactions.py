"""D02: accounts and postings with seeded typologies and decoys.

Also seeds the transactions behind the D03 alert scenarios and records each account's
history before the ledger window. The answer key is built in ``d02_answer_key``.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import TypedDict

from fsi_workshop.datasets.common import (
    BANK,
    WEALTH,
    add_months,
    cents,
    day_at,
    fake_card,
    fake_iban_de,
    iso_utc,
    mask_pan,
    masked_account,
)
from fsi_workshop.datasets.d01_customers import (
    BG_FIRST_NAMES,
    BG_LAST_NAMES,
    STREET_NAMES,
    US_CITIES,
)

# ---------------------------------------------------------------------------
# D02. Accounts and transactions with seeded typologies (notebook 40, fraud, AML)
# ---------------------------------------------------------------------------

D02_START = date(2026, 10, 1)
D02_END = date(2026, 11, 30)
D02_AS_OF = D02_END.isoformat()
# Account history is a snapshot taken the day before the ledger starts.
HISTORY_AS_OF = D02_START - timedelta(days=1)
HISTORY_MONTHS = [(2025, 10), (2025, 11), (2025, 12), *((2026, m) for m in range(1, 10))]
HOLIDAY_SURGE_START = date(2026, 11, 23)
GEO_VELOCITY_DAY = date(2026, 11, 21)

ACCOUNT_PRODUCTS = {  # product: (account_class, card kind)
    "checking": ("deposit", "debit"),
    "joint_checking": ("deposit", "debit"),
    "savings": ("deposit", None),
    "business_checking": ("deposit", "debit"),
    "business_savings": ("deposit", None),
    "credit_card": ("credit", "credit"),
    "commercial_card": ("credit", "credit"),
    "line_of_credit": ("credit", None),
}
CREDIT_LIMITS = {"credit_card": [2500, 5000, 8000, 12000, 20000],
                 "commercial_card": [15000, 25000, 50000],
                 "line_of_credit": [100000, 250000, 500000]}

EMPLOYERS = ["Northgate Health Partners", "Brightline Logistics", "Cobalt Ridge Software",
             "Juniper Valley Schools", "Silverfern Hospitality", "Halverson Civil Engineering"]
UTILITIES = ["Riverbend Power Cooperative", "Tri-Lakes Water Authority", "Halcyon Fiber Internet"]
LANDLORDS = ["Maple Court Residences", "Granary Lofts Management", "Harbor Point Apartments"]
MERCHANTS = [("Corner Basket Grocers", "5411"), ("Pumpkin Hollow Fuel", "5541"),
             ("Lumen Street Cafe", "5812"), ("Bluebird Pharmacy", "5912"),
             ("Gearloft Outdoor", "5941"), ("Parcel and Pine Books", "5942"),
             ("Starling Cinema", "7832"), ("Wayfarer Rideshare", "4121")]
SUPPLIERS = ["Coastal Dry Goods Co-op", "Northfield Packaging", "Arbor Lane Produce",
             "Keystone Cold Chain", "Summit Office Supply", "Redbank Equipment Leasing"]
BUSINESS_PAYERS = ["Harbor Point Hospitality Group", "Bellwether Schools Food Service",
                   "Crescent Hotels Collective", "Linden Senior Living"]
OTHER_BANKS = ["Harbor Point Community Bank", "First Lantern Savings", "Copper Valley Credit Union"]

class _OperatingProfile(TypedDict):
    inflows: list[tuple[str, str]]
    payers: list[str]
    outflows: list[tuple[str, str]]
    payees: list[str]


OPERATING_PROFILES: dict[str, _OperatingProfile] = {
    "distribution": {"inflows": [("card_settlement", "Merchant services settlement"),
                                 ("wire_in", "Customer payment"), ("ach_in", "Customer payment")],
                     "payers": BUSINESS_PAYERS,
                     "outflows": [("ach_out", "Supplier payment"), ("ach_out", "Payroll batch")],
                     "payees": SUPPLIERS},
    "restaurant": {"inflows": [("card_settlement", "Merchant services settlement")],
                   "payers": [], "outflows": [("ach_out", "Food supplier payment"),
                                              ("ach_out", "Payroll batch")],
                   "payees": ["Arbor Lane Produce", "Coastal Dry Goods Co-op"]},
    "dental": {"inflows": [("ach_in", "Dental plan reimbursement"),
                           ("card_settlement", "Patient card settlement")],
               "payers": ["Keel Mutual Dental Plan", "Pinecrest Benefit Administrators"],
               "outflows": [("ach_out", "Clinical supplies"), ("ach_out", "Dental lab fees")],
               "payees": ["Brightsmile Clinical Supply", "Oakridge Dental Laboratory"]},
    "construction": {"inflows": [("wire_in", "Progress payment")],
                     "payers": ["Linden Senior Living", "Crescent Hotels Collective"],
                     "outflows": [("ach_out", "Subcontractor payment"),
                                  ("ach_out", "Materials supplier"), ("ach_out", "Payroll batch")],
                     "payees": ["Granite Hollow Concrete", "Redbank Equipment Leasing"]},
    "consulting": {"inflows": [("ach_in", "Client payment"), ("wire_in", "Client payment")],
                   "payers": BUSINESS_PAYERS,
                   "outflows": [("ach_out", "Contractor payment"),
                                ("ach_out", "Software subscriptions")],
                   "payees": ["Summit Office Supply", "Northfield Packaging"]},
}

# Named seeded patterns. ``expected_flag`` is the answer: should monitoring flag it?
# Placeholders in braces are filled from the seeded postings (see ``_pattern_name``).
D02_TYPOLOGIES = {
    "TYP-STR-01": ("typology", "structuring",
                   "Cash deposits just below the $10,000 CTR threshold across three branches"),
    "TYP-FAN-01": ("typology", "fan_out",
                   "One large inbound wire fanned out to {beneficiaries} new beneficiaries "
                   "within {hours} hours"),
    "TYP-GEO-01": ("typology", "geo_velocity",
                   "Card-present use in Columbus and Lisbon {minutes} minutes apart"),
    "TYP-CTS-01": ("typology", "card_testing",
                   "Nine micro-authorisations at unrelated online merchants, then a large purchase"),
    "DEC-CSH-01": ("decoy", "large_cash_with_ctr",
                   "Weekly cash deposits above $10,000 with a CTR filed each time"),
    "DEC-PAY-01": ("decoy", "payroll_fan_out",
                   "Recurring payroll to the same eight employees every two weeks"),
    "DEC-TRV-01": ("decoy", "notified_travel",
                   "Foreign card use inside a notified travel window, with plausible timing"),
}

# Background alert scenarios D03 is built on. The disposition is the answer key.
AML_SCENARIOS = [
    {"scenario": "round_amount_wires", "rule_id": "TM-RND-02", "party": "individual",
     "disposition": "escalate_to_case", "typology": "unexplained_round_amount_wires"},
    {"scenario": "rapid_in_out", "rule_id": "TM-RIO-03", "party": "individual",
     "disposition": "sar_recommended", "typology": "funnel_account"},
    {"scenario": "cash_below_threshold", "rule_id": "TM-STR-01", "party": "individual",
     "disposition": "sar_recommended", "typology": "structuring"},
    {"scenario": "dormant_reactivation", "rule_id": "TM-DOR-04", "party": "individual",
     "disposition": "escalate_to_case", "typology": "dormant_account_reactivation"},
    {"scenario": "third_party_cash", "rule_id": "TM-TPC-05", "party": "business",
     "disposition": "escalate_to_case", "typology": "third_party_cash_deposits"},
    {"scenario": "elder_exploitation", "rule_id": "TM-ELD-06", "party": "elderly",
     "disposition": "escalate_to_case", "typology": "elder_financial_exploitation"},
    {"scenario": "seasonal_business_spike", "rule_id": "TM-VEL-07", "party": "business",
     "disposition": "close_false_positive", "typology": "explained_volume_spike"},
    {"scenario": "property_sale_proceeds", "rule_id": "TM-LRG-08", "party": "individual",
     "disposition": "close_false_positive", "typology": "explained_large_inbound"},
    {"scenario": "invoice_mismatch_wires", "rule_id": "TM-TBML-09", "party": "business",
     "disposition": "escalate_to_case", "typology": "trade_based_money_laundering"},
]
AML_BACKGROUND_ALERTS = 24
# The seasonal-spike scenario only goes to card-taking businesses whose trade peaks before
# the holidays, so the explanation fits the customer. Invoice-mismatch wires go to
# businesses that import goods; each invoice names the goods for that trade.
HOLIDAY_PEAK_INDUSTRIES = {"Retail bakery", "Coffee roasting and wholesale"}
TRADE_GOODS = {"Textile wholesale": "cotton yarn", "Marine hardware retail": "marine fittings",
               "Commercial printing": "coated paper stock",
               "Automotive repair": "replacement body panels"}

FAN_OUT_SOURCE = ("Vantrell Commodities Ltd", "GB", "Thamesmead Merchant Bank")
FAN_OUT_BENEFICIARIES = [
    ("Novaliss Shipping & Trading FZE", "AE"), ("Quillmark Holdings B.V.", "NL"),
    ("Scheldtpoint Quay Services BV", "BE"), ("Vistrell Cargo Partners Sp. z o.o.", "PL"),
    ("Ionara Harbour Consulting Ltd", "CY"), ("Pearlwick Trading Ltd", "HK"),
    ("Tanjong Brightwater Freight Pte Ltd", "SG"), ("Corvanta Crate Logistics AS", "TR"),
    ("Kuraveli Trade LLC", "GE"), ("Danuvia Bend Supply Kft", "HU"),
    ("Saarvik Timber Export OU", "EE"), ("Liffeyholm Wharf Advisory Ltd", "IE"),
]
CARD_TESTING_ATTEMPTS = [
    (12, 0.50, "Pixelmint Games", "5815", "declined"),
    (13, 1.00, "Brightquill eBooks", "5815", "posted"),
    (13, 1.00, "Sundial Streaming", "4899", "declined"),
    (14, 0.75, "Cloudberry Donations", "8398", "posted"),
    (15, 2.00, "Tinker Parcel Lockers", "4215", "declined"),
    (16, 1.25, "Quokka Apps", "5818", "posted"),
    (17, 0.50, "Ember Recipes Online", "5815", "declined"),
    (18, 1.99, "Nimbus Photo Prints", "7395", "posted"),
    (19, 1.00, "Willowcast Radio", "4899", "posted"),
]
A1_BRANCHES = [("Norfolk Main branch", "Norfolk", "VA"), ("Lynnhaven branch", "Virginia Beach", "VA"),
               ("Greenbrier branch", "Chesapeake", "VA")]
COPPERLEAF_STAFF = ["Keziah Marchetti", "Oriel Dunmore", "Pippa Lockwood", "Soren Ivers",
                    "Briar Jessop", "Florian Kincaid", "Yara Pemberton", "Thea Rosales"]


def _cp(name: str, account_ref: str, bank: str, country: str) -> dict:
    return {"account_ref": account_ref, "bank": bank, "country": country, "name": name}


def _merchant(name: str, mcc: str, city: str | None, country: str, card_present: bool) -> dict:
    return {"card_present": card_present, "city": city, "country": country, "mcc": mcc,
            "name": name}


def _place(name: str, city: str, region: str | None, country: str) -> dict:
    return {"city": city, "country": country, "name": name, "region": region}


class _Ledger:
    """Collects transaction drafts and the patterns they belong to."""

    def __init__(self) -> None:
        self.drafts: list[dict] = []
        self.patterns: list[dict] = []
        self._order = 0

    def add(self, account: dict, when: datetime, direction: str, amount: float, channel: str,
            description: str, *, counterparty: dict | None = None,
            merchant: dict | None = None, location: dict | None = None,
            status: str = "posted", decline_reason: str | None = None,
            original: tuple[float, str] | None = None, ctr_reference: str | None = None,
            tag: str | None = None) -> dict:
        self._order += 1
        row = {
            "account_id": account["account_id"], "amount": round(amount, 2),
            "booked_at": iso_utc(when), "channel": channel, "counterparty": counterparty,
            "ctr_reference": ctr_reference, "currency": "USD",
            "customer_id": account["customer_id"], "decline_reason": decline_reason,
            "description": description, "direction": direction, "location": location,
            "merchant": merchant, "original_amount": original[0] if original else None,
            "original_currency": original[1] if original else None,
            "record_type": "transaction", "status": status, "synthetic": True,
            "transaction_id": "", "_order": self._order, "_tag": tag,
        }
        self.drafts.append(row)
        return row

    def pattern(self, pattern_id: str, account: dict, **meta: object) -> None:
        self.patterns.append({"pattern_id": pattern_id, "customer_id": account["customer_id"],
                              "account_ids": [account["account_id"]], **meta})


def _open_accounts(rng: random.Random, customers: list[dict]) -> list[dict]:
    accounts: list[dict] = []
    serial = 200001
    for customer in customers:
        for product in customer["products"]:
            if product not in ACCOUNT_PRODUCTS:
                continue
            account_class, card_kind = ACCOUNT_PRODUCTS[product]
            account = {
                "account_class": account_class, "account_id": f"MB-ACC-{serial}",
                "card": None, "credit_limit": None, "customer_id": customer["customer_id"],
                "opened_on": customer["relationship_since"], "product": product, "_pan": None,
            }
            if account_class == "credit":
                account["credit_limit"] = float(rng.choice(CREDIT_LIMITS[product]))
            if card_kind:
                network = "visa" if card_kind == "debit" or rng.random() < 0.6 else "mastercard"
                pan = fake_card(rng, network)
                account["_pan"] = pan
                account["card"] = {"card_id": f"CARD-{serial}", "kind": card_kind,
                                   "network": network, "pan_masked": mask_pan(pan),
                                   "travel_notice": None}
            accounts.append(account)
            serial += 1
    return accounts


def _background_activity(rng: random.Random, ledger: _Ledger, account: dict, customer: dict,
                         count: int, skip: frozenset[str] = frozenset(),
                         quiet_days: frozenset[date] = frozenset()) -> None:
    """Everyday postings. ``skip`` drops business posting kinds a seeded scenario owns, and a
    posting drawn on one of ``quiet_days`` moves a day earlier (draws stay the same)."""
    city, country = customer["home"]["city"], customer["home"]["country"]
    region = customer["home"]["region"]
    product = account["product"]
    span = (D02_END - D02_START).days
    for _ in range(count):
        day = D02_START + timedelta(days=rng.randint(0, span))
        if day in quiet_days:
            day -= timedelta(days=1)
        when = day_at(day, rng.randint(7, 21), rng.randint(0, 59))
        if product in ("checking", "joint_checking"):
            kind = rng.choice(["payroll", "card", "card", "utility", "rent", "p2p", "atm"])
            if kind == "payroll":
                employer = rng.choice(EMPLOYERS)
                ledger.add(account, when, "credit", rng.uniform(1800, 5200), "ach_in",
                           f"Payroll {employer}", counterparty=_cp(
                               employer, masked_account(rng), rng.choice(OTHER_BANKS), "US"))
            elif kind == "card":
                name, mcc = rng.choice(MERCHANTS)
                ledger.add(account, when, "debit", rng.uniform(8, 240), "card_purchase", name,
                           merchant=_merchant(name, mcc, city, country, True))
            elif kind in ("utility", "rent"):
                payee = rng.choice(UTILITIES if kind == "utility" else LANDLORDS)
                low, high = (45, 320) if kind == "utility" else (1100, 2600)
                ledger.add(account, when, "debit", rng.uniform(low, high), "ach_out",
                           f"{'Utility' if kind == 'utility' else 'Rent'} payment {payee}",
                           counterparty=_cp(payee, masked_account(rng),
                                            rng.choice(OTHER_BANKS), "US"))
            elif kind == "p2p":
                friend = f"{rng.choice(BG_FIRST_NAMES)} {rng.choice(BG_LAST_NAMES)}"
                ledger.add(account, when, "debit", rng.uniform(20, 400), "p2p_out",
                           f"P2P transfer to {friend}",
                           counterparty=_cp(friend, masked_account(rng),
                                            rng.choice(OTHER_BANKS), "US"))
            else:
                ledger.add(account, when, "debit", float(rng.choice([40, 60, 100, 200, 300])),
                           "atm_withdrawal", "ATM withdrawal",
                           location=_place(f"ATM {city} {rng.choice(STREET_NAMES)}", city,
                                           region, country))
        elif product in ("savings", "business_savings"):
            if rng.random() < 0.5:
                ledger.add(account, when, "credit", rng.uniform(0.5, 40), "interest",
                           "Interest paid")
            else:
                ledger.add(account, when, "credit", rng.uniform(100, 2500), "internal_transfer",
                           "Transfer from checking")
        elif product in ("credit_card", "commercial_card"):
            if rng.random() < 0.75:
                name, mcc = rng.choice(MERCHANTS)
                high = 900 if product == "credit_card" else 6000
                ledger.add(account, when, "debit", rng.uniform(15, high), "card_purchase", name,
                           merchant=_merchant(name, mcc, city, country, True))
            else:
                ledger.add(account, when, "credit", rng.uniform(200, 1500), "card_payment",
                           "Payment received, thank you")
        elif product == "business_checking":
            kind = rng.choice([k for k in ("settlement", "supplier", "payroll", "check", "wire")
                               if k not in skip])
            if kind == "settlement":
                ledger.add(account, when, "credit", rng.uniform(2500, 38000), "card_settlement",
                           "Merchant services settlement")
            elif kind == "supplier":
                supplier = rng.choice(SUPPLIERS)
                ledger.add(account, when, "debit", rng.uniform(1500, 42000), "ach_out",
                           f"Supplier payment {supplier}", counterparty=_cp(
                               supplier, masked_account(rng), rng.choice(OTHER_BANKS), "US"))
            elif kind == "payroll":
                ledger.add(account, when, "debit", rng.uniform(8000, 65000), "ach_out",
                           "Payroll batch")
            elif kind == "check":
                ledger.add(account, when, "credit", rng.uniform(800, 15000), "check_deposit",
                           "Check deposit")
            else:
                payer = rng.choice(BUSINESS_PAYERS)
                ledger.add(account, when, "credit", rng.uniform(5000, 90000), "wire_in",
                           f"Customer payment {payer}", counterparty=_cp(
                               payer, masked_account(rng), rng.choice(OTHER_BANKS), "US"))
        elif product == "line_of_credit":
            kind = rng.choice(["draw", "interest", "payment"])
            if kind == "draw":
                ledger.add(account, when, "debit", rng.uniform(10000, 60000), "loc_draw",
                           "Line of credit draw")
            elif kind == "interest":
                ledger.add(account, when, "debit", rng.uniform(300, 2500), "interest",
                           "Interest charge")
            else:
                ledger.add(account, when, "credit", rng.uniform(5000, 40000), "loc_payment",
                           "Line of credit payment")


def _operating_activity(rng: random.Random, ledger: _Ledger, account: dict,
                        monthly_revenue: float, profile: str) -> None:
    """Month-by-month inflows near a stated revenue, and outflows a little below it."""
    spec = OPERATING_PROFILES[profile]
    for year, month in ((2026, 10), (2026, 11)):
        weights = [rng.uniform(0.8, 1.2) for _ in range(4)]
        for k, weight in enumerate(weights):
            day = date(year, month, 3 + 6 * k + rng.randint(0, 2))
            channel, label = spec["inflows"][k % len(spec["inflows"])]
            payer = rng.choice(spec["payers"]) if spec["payers"] else None
            amount = monthly_revenue * weight / sum(weights)
            ledger.add(account, day_at(day, rng.randint(8, 17), rng.randint(0, 59)), "credit",
                       amount, channel, f"{label} {payer}" if payer else label,
                       counterparty=_cp(payer, masked_account(rng), rng.choice(OTHER_BANKS),
                                        "US") if payer else None)
        spend = monthly_revenue * rng.uniform(0.88, 0.95)
        weights = [rng.uniform(0.8, 1.2) for _ in range(4)]
        for k, weight in enumerate(weights):
            day = date(year, month, 4 + 6 * k + rng.randint(0, 2))
            channel, label = spec["outflows"][k % len(spec["outflows"])]
            payee = None if label == "Payroll batch" else rng.choice(spec["payees"])
            ledger.add(account, day_at(day, rng.randint(8, 17), rng.randint(0, 59)), "debit",
                       spend * weight / sum(weights), channel,
                       f"{label} {payee}" if payee else label,
                       counterparty=_cp(payee, masked_account(rng), rng.choice(OTHER_BANKS),
                                        "US") if payee else None)


def _seed_structuring(rng: random.Random, ledger: _Ledger, account: dict) -> None:
    main = _place(*A1_BRANCHES[0], "US")
    for day in (2, 9, 16, 23, 30):
        ledger.add(account, day_at(date(2026, 10, day), 16, rng.randint(0, 59)), "credit",
                   rng.uniform(2100, 3800), "cash_deposit", "Cash deposit", location=main,
                   tag="A1-CASH-BASELINE")
    for k, day in enumerate((2, 3, 4, 5, 6, 9, 10, 12)):
        ledger.add(account, day_at(date(2026, 11, day), rng.randint(10, 16), rng.randint(0, 59)),
                   "credit", float(rng.randrange(9050, 9951, 50)), "cash_deposit",
                   "Cash deposit (conducted by G. Marsh)",
                   location=_place(*A1_BRANCHES[k % 3], "US"), tag="TYP-STR-01")


def _seed_fan_out(rng: random.Random, ledger: _Ledger, account: dict) -> None:
    shippers = [("Elbmarsch Export Partners", "DE"), ("Nordkap Seafood Trading", "NL"),
                ("Rheinbogen Machine Parts", "DE"), ("Lauenstein Paper Mills", "BE")]
    for k, (name, country) in enumerate(shippers):
        ref = fake_iban_de(rng) if country == "DE" else masked_account(rng)
        ledger.add(account, day_at(date(2026, 10, 6 + 7 * k), 9, rng.randint(0, 59)), "credit",
                   rng.uniform(18000, 65000), "wire_in", f"Freight invoice settlement {name}",
                   counterparty=_cp(name, ref, f"Correspondent bank ({country})", country))
    carriers = ["Atlantic Gannet Lines", "Skagerrak Feeder Services", "Gannet and Puffin Drayage",
                "Container terminal handling charges"]
    for k, name in enumerate(carriers):
        ledger.add(account, day_at(date(2026, 10, 8 + 7 * k), 11, rng.randint(0, 59)), "debit",
                   rng.uniform(8000, 40000), "wire_out", f"Carrier payment {name}",
                   counterparty=_cp(name, fake_iban_de(rng), "Correspondent bank (DE)", "DE"))
    source, country, bank = FAN_OUT_SOURCE
    ledger.add(account, datetime(2026, 11, 9, 10, 14), "credit", 480000.00, "wire_in",
               f"Incoming wire {source} ref VC-7781",
               counterparty=_cp(source, masked_account(rng), bank, country), tag="TYP-FAN-01")
    for k, (name, country) in enumerate(FAN_OUT_BENEFICIARIES):
        ledger.add(account, datetime(2026, 11, 9, 15, 0) + timedelta(minutes=150 * k), "debit",
                   float(rng.randrange(36500, 40901, 100)), "wire_out", f"Outgoing wire {name}",
                   counterparty=_cp(name, masked_account(rng),
                                    f"Correspondent bank ({country})", country),
                   tag="TYP-FAN-01")


def _seed_geo_velocity(ledger: _Ledger, account: dict) -> None:
    ledger.add(account, day_at(GEO_VELOCITY_DAY, 14, 5), "debit", 64.20, "card_purchase",
               "Corner Basket Grocers",
               merchant=_merchant("Corner Basket Grocers", "5411", "Columbus", "US", True),
               tag="TYP-GEO-01")
    ledger.add(account, day_at(GEO_VELOCITY_DAY, 14, 52), "debit", 1180.00, "card_purchase",
               "Alfama Digital Store",
               merchant=_merchant("Alfama Digital Store", "5732", "Lisbon", "PT", True),
               original=(1092.59, "EUR"), tag="TYP-GEO-01")
    ledger.add(account, day_at(GEO_VELOCITY_DAY, 15, 10), "debit", 432.00, "atm_withdrawal",
               "ATM withdrawal", location=_place("ATM Rua Augusta", "Lisbon", None, "PT"),
               original=(400.00, "EUR"), tag="TYP-GEO-01")


def _seed_card_testing(ledger: _Ledger, account: dict) -> None:
    for minute, amount, name, mcc, status in CARD_TESTING_ATTEMPTS:
        ledger.add(account, datetime(2026, 11, 18, 3, minute), "debit", amount, "card_purchase",
                   name, merchant=_merchant(name, mcc, None, "US", False), status=status,
                   decline_reason="cvv_mismatch" if status == "declined" else None,
                   tag="TYP-CTS-01")
    ledger.add(account, datetime(2026, 11, 18, 3, 26), "debit", 1249.99, "card_purchase",
               "VoltCart Electronics",
               merchant=_merchant("VoltCart Electronics", "5732", None, "US", False),
               tag="TYP-CTS-01")


def _seed_decoys(rng: random.Random, ledger: _Ledger, cash_account: dict,
                 payroll_account: dict, travel_account: dict) -> None:
    branch = _place("Providence Downtown branch", "Providence", "RI", "US")
    weeks = [date(2026, 10, 5), date(2026, 10, 13), date(2026, 10, 19), date(2026, 10, 26),
             date(2026, 11, 2), date(2026, 11, 9), date(2026, 11, 16), date(2026, 11, 23)]
    for k, day in enumerate(weeks):
        ledger.add(cash_account, day_at(day, 10, rng.randint(0, 59)), "credit",
                   float(rng.randrange(12400, 17901)), "cash_deposit",
                   "Cash deposit (weekend receipts)", location=branch,
                   ctr_reference=f"CTR-2026-{1101 + k}", tag="DEC-CSH-01")
    staff = [(name, round(rng.uniform(2100, 4800), 2), masked_account(rng))
             for name in COPPERLEAF_STAFF]
    for day in (date(2026, 11, 13), date(2026, 11, 27)):
        for k, (name, amount, ref) in enumerate(staff):
            ledger.add(payroll_account, day_at(day, 6, k), "debit", amount, "ach_out",
                       f"Payroll direct deposit {name}",
                       counterparty=_cp(name, ref, OTHER_BANKS[k % 3], "US"), tag="DEC-PAY-01")
    travel_account["card"]["travel_notice"] = {"countries": ["PT"], "from": "2026-11-14",
                                               "to": "2026-11-24"}
    trip = [
        (datetime(2026, 11, 12, 18, 20), 54.10, "Corner Basket Grocers", "5411", "Rochester",
         "US", None),
        (datetime(2026, 11, 15, 16, 2), 642.18, "Casa Andorinha Guesthouse", "7011", "Lisbon",
         "PT", 594.61),
        (datetime(2026, 11, 16, 20, 45), 88.40, "Tasca Sardinheira", "5812", "Lisbon", "PT",
         81.85),
        (datetime(2026, 11, 19, 13, 30), 61.10, "Ribeira Riverside Grill", "5812", "Porto", "PT",
         56.57),
        (datetime(2026, 11, 21, 11, 5), 27.00, "Azulejo Lane Gift Shop", "5999", "Porto", "PT",
         25.00),
        (datetime(2026, 11, 23, 9, 40), 19.80, "Farmacia Rua Nova", "5912", "Lisbon", "PT",
         18.33),
        (datetime(2026, 11, 26, 19, 15), 72.35, "Corner Basket Grocers", "5411", "Rochester",
         "US", None),
    ]
    for when, amount, name, mcc, city, country, eur in trip:
        ledger.add(travel_account, when, "debit", amount, "card_purchase", name,
                   merchant=_merchant(name, mcc, city, country, True),
                   original=(eur, "EUR") if eur else None, tag="DEC-TRV-01")


def _seed_aml_scenario(rng: random.Random, ledger: _Ledger, scenario: str, account: dict,
                       customer: dict, tag: str) -> None:
    day: int | date
    city, region = customer["home"]["city"], customer["home"]["region"]
    if scenario == "round_amount_wires":
        payee = rng.choice(["Selwyn Crest Holdings LLC", "Marlowe Bay Ventures LLC",
                            "Orrin Vale Trading Co"])
        for day, amount in ((3, 15000.0), (10, 20000.0), (17, 25000.0)):
            ledger.add(account, day_at(date(2026, 11, day), 11, rng.randint(0, 59)), "debit",
                       amount, "wire_out", f"Outgoing wire {payee}",
                       counterparty=_cp(payee, masked_account(rng), rng.choice(OTHER_BANKS),
                                        "US"), tag=tag)
    elif scenario == "rapid_in_out":
        total = 0.0
        for k in range(6):
            sender = f"{rng.choice(BG_FIRST_NAMES)} {rng.choice(BG_LAST_NAMES)}"
            amount = round(rng.uniform(900, 2400), 2)
            total += amount
            ledger.add(account, day_at(date(2026, 11, 16 + k // 2), 9 + 4 * (k % 2),
                                    rng.randint(0, 59)), "credit", amount, "p2p_in",
                       f"P2P transfer from {sender}",
                       counterparty=_cp(sender, masked_account(rng), rng.choice(OTHER_BANKS),
                                        "US"), tag=tag)
        ledger.add(account, datetime(2026, 11, 19, 10, 12), "debit", round(total * 0.96, 2),
                   "wire_out", "Outgoing wire Larchmont Digital Exchange",
                   counterparty=_cp("Larchmont Digital Exchange", masked_account(rng),
                                    rng.choice(OTHER_BANKS), "US"), tag=tag)
    elif scenario == "cash_below_threshold":
        branches = [f"{city} Main branch", f"{city} Eastside branch"]
        for k, day in enumerate((4, 6, 10, 12)):
            ledger.add(account, day_at(date(2026, 11, day), 12, rng.randint(0, 59)), "credit",
                       float(rng.randrange(8200, 9601, 100)), "cash_deposit", "Cash deposit",
                       location=_place(branches[k % 2], city, region, "US"), tag=tag)
    elif scenario == "dormant_reactivation":
        ledger.add(account, datetime(2026, 11, 4, 9, 30), "credit", 48000.00, "wire_in",
                   "Incoming wire Kellerman Estate Services",
                   counterparty=_cp("Kellerman Estate Services", masked_account(rng),
                                    "Correspondent bank (GB)", "GB"), tag=tag)
        for day, amount in ((5, 15500.0), (6, 14800.0), (9, 14900.0)):
            payee = f"{rng.choice(BG_FIRST_NAMES)} {rng.choice(BG_LAST_NAMES)}"
            ledger.add(account, day_at(date(2026, 11, day), 14, rng.randint(0, 59)), "debit", amount,
                       "wire_out", f"Outgoing wire {payee}",
                       counterparty=_cp(payee, masked_account(rng), rng.choice(OTHER_BANKS),
                                        "US"), tag=tag)
    elif scenario == "third_party_cash":
        far = [c for c in sorted(US_CITIES) if c != city][:5]
        for k, day in enumerate((2, 4, 6, 10, 13)):
            far_city = far[k]
            ledger.add(account, day_at(date(2026, 11, day), 13, rng.randint(0, 59)), "credit",
                       rng.uniform(3000, 7500), "cash_deposit",
                       "Cash deposit by third party (depositor is not an authorised signer)",
                       location=_place(f"{far_city} Main branch", far_city,
                                       US_CITIES[far_city][0], "US"), tag=tag)
    elif scenario == "elder_exploitation":
        for day, amount in ((6, 9500.0), (11, 14000.0), (16, 22000.0)):
            ledger.add(account, day_at(date(2026, 11, day), 15, rng.randint(0, 59)), "debit",
                       amount, "wire_out", "Outgoing wire Harbor Glen Investment Club",
                       counterparty=_cp("Harbor Glen Investment Club", masked_account(rng),
                                        rng.choice(OTHER_BANKS), "US"), tag=tag)
    elif scenario == "seasonal_business_spike":
        weekly = [date(2026, 10, 6) + timedelta(days=7 * k) for k in range(7)]
        for day in weekly:  # ordinary Tuesday settlements up to 2026-11-17
            ledger.add(account, day_at(day, 18, rng.randint(0, 59)), "credit",
                       rng.uniform(4000, 6000), "card_settlement", "Merchant services settlement",
                       tag=tag)
        for day in (23, 24, 25, 27, 30):  # holiday trade; 26 November is Thanksgiving
            ledger.add(account, day_at(date(2026, 11, day), 18, rng.randint(0, 59)), "credit",
                       rng.uniform(14000, 19000), "card_settlement",
                       "Merchant services settlement", tag=tag)
    elif scenario == "property_sale_proceeds":
        ledger.add(account, datetime(2026, 11, 6, 15, 20), "credit", 412000.00, "wire_in",
                   "Sale proceeds 18 Juniper Lane",
                   counterparty=_cp("Hollis and Brightwell Title Services", masked_account(rng),
                                    rng.choice(OTHER_BANKS), "US"), tag=tag)
        ledger.add(account, datetime(2026, 11, 9, 10, 5), "debit", 300000.00, "internal_transfer",
                   f"Transfer to {WEALTH} brokerage account", tag=tag)
    elif scenario == "invoice_mismatch_wires":
        supplier, goods = "Sunfield Trading Co", TRADE_GOODS[customer["industry"]]
        for month, days, low, high in ((10, (7, 21), 8000, 12000), (11, (4, 12, 20), 34000, 46000)):
            for day in days:
                ledger.add(account, day_at(date(2026, month, day), 11, rng.randint(0, 59)), "debit",
                           rng.uniform(low, high), "wire_out",
                           f"Invoice payment {supplier}, {goods}",
                           counterparty=_cp(supplier, masked_account(rng),
                                            "Correspondent bank (HK)", "HK"), tag=tag)


def _scenario_fits(scenario: str, customer: dict) -> bool:
    """Scenarios go to customers whose profile makes the story plausible."""
    if scenario == "dormant_reactivation":  # long enough with the bank to have gone dormant
        return customer["relationship_since"] <= "2024-12-31"
    holiday = (customer["industry"] in HOLIDAY_PEAK_INDUSTRIES
               and "merchant_services" in customer["products"])
    if scenario == "seasonal_business_spike":
        return holiday
    if scenario == "invoice_mismatch_wires":
        return customer["industry"] in TRADE_GOODS
    return not holiday  # keep the holiday-peak businesses for the seasonal scenario


def _choose_aml_subjects(rng: random.Random, customers: list[dict],
                         accounts: dict[tuple[str, str], dict]) -> list[tuple[dict, dict, dict]]:
    background = [c for c in customers if c["customer_id"] >= "MFG-C-10012"]
    individuals = [c for c in background if (c["customer_id"], "checking") in accounts
                   and int(c["date_of_birth"][:4]) >= 1950]
    elderly = [c for c in background if (c["customer_id"], "checking") in accounts
               and int(c["date_of_birth"][:4]) < 1950]
    businesses = [c for c in background if (c["customer_id"], "business_checking") in accounts]
    for pool in (individuals, elderly, businesses):
        rng.shuffle(pool)
    pools = {"individual": individuals, "elderly": elderly, "business": businesses}
    chosen = []
    for index in range(AML_BACKGROUND_ALERTS):
        spec = AML_SCENARIOS[index % len(AML_SCENARIOS)]
        pool = pools[spec["party"]]
        position = next((i for i, c in enumerate(pool) if _scenario_fits(spec["scenario"], c)),
                        None)
        if position is None:
            raise RuntimeError(f"no background customer left for {spec['scenario']}")
        customer = pool.pop(position)
        product = "business_checking" if spec["party"] == "business" else "checking"
        chosen.append((spec, customer, accounts[(customer["customer_id"], product)]))
    return chosen


def _settle_credit(account: dict, posted: list[dict], base: int) -> tuple[int, int]:
    """Opening amount owed (in cents) and the net movement for a credit product.

    The amount owed never passes the credit limit: a background purchase or draw is
    declined when it would leave too little room for the seeded and bank-initiated debits
    still to come. The opening amount owed rises only as far as a payment needs to keep it
    from going negative; an overpayment beyond that leaves a credit balance (bulk mode).
    """
    limit = cents(account["credit_limit"])
    values = [cents(row["amount"]) for row in posted]
    optional = [row["direction"] == "debit" and row["_tag"] is None
                and row["channel"] in ("card_purchase", "loc_draw") for row in posted]
    reserve = [0] * (len(posted) + 1)  # room the debits that must post still need
    for i in range(len(posted) - 1, -1, -1):
        must = posted[i]["direction"] == "debit" and not optional[i]
        reserve[i] = reserve[i + 1] + (values[i] if must else 0)
    opening = base
    for _ in range(20):  # each round raises the opening amount, so this settles quickly
        owed, lowest, peak, declined = opening, opening, opening, []
        for i, row in enumerate(posted):
            if row["direction"] == "debit":
                if optional[i] and owed + values[i] + reserve[i + 1] > limit:
                    declined.append(row)
                    continue
                owed += values[i]
            else:
                owed -= values[i]
            lowest, peak = min(lowest, owed), max(peak, owed)
        if lowest >= 0 or opening + reserve[0] >= limit:
            break
        opening = min(limit - reserve[0], opening - lowest)
    if peak > limit:
        raise RuntimeError(f"{account['account_id']}: seeded postings pass the credit limit")
    for row in declined:
        row["status"], row["decline_reason"] = "declined", "insufficient_credit"
    return opening, owed - opening


def _finalize_ledger(rng: random.Random, accounts: list[dict], ledger: _Ledger) -> list[dict]:
    """Order and number the transactions, then derive balances. Deposit accounts never go
    negative, and a credit product's amount owed stays between zero and its limit."""
    ledger.drafts.sort(key=lambda r: (r["booked_at"], r["account_id"], r["_order"]))
    for index, row in enumerate(ledger.drafts, start=1):
        row["transaction_id"] = f"TXN-26-{index:06d}"
    posted: dict[str, list[dict]] = {a["account_id"]: [] for a in accounts}
    for row in ledger.drafts:
        if row["status"] == "posted":
            posted[row["account_id"]].append(row)
    rows = []
    for account in accounts:
        if account["account_class"] == "deposit":
            base = cents(rng.uniform(1500, 25000) if account["product"] in ("checking",
                          "joint_checking", "savings") else rng.uniform(20000, 180000))
        else:
            base = cents(rng.uniform(0, 0.3) * account["credit_limit"])
        # Drawn for every account so the draws stay in step; only deposit accounts use it.
        cushion = cents(rng.uniform(250, 2500))
        if account["account_class"] == "deposit":
            running = lowest = 0
            for row in posted[account["account_id"]]:
                running += cents(row["amount"]) * (1 if row["direction"] == "credit" else -1)
                lowest = min(lowest, running)
            opening = max(base, -lowest + cushion)
        else:
            opening, running = _settle_credit(account, posted[account["account_id"]], base)
        current = opening + running
        rows.append({
            "account_class": account["account_class"], "account_id": account["account_id"],
            "as_of": D02_AS_OF, "brand": BANK, "card": account["card"],
            "credit_limit": account["credit_limit"], "currency": "USD",
            "current_balance": current / 100, "customer_id": account["customer_id"],
            "opened_on": account["opened_on"], "opening_balance": opening / 100,
            "opening_balance_date": D02_START.isoformat(), "product": account["product"],
            "record_type": "account", "status": "open", "synthetic": True,
        })
    return rows


def _account_history(rng: random.Random, account: dict, postings: list[dict],
                     scenario: str | None) -> dict:
    """What the core system recorded before the ledger window, as of ``HISTORY_AS_OF``.

    Dormant accounts get a last customer activity more than 12 months back; business
    accounts that take card payments get twelve months of card settlements, with last
    year's holiday peak for the seasonal-spike scenario.
    """
    if scenario == "dormant_reactivation":
        last = date(2025, rng.randint(2, 7), rng.randint(1, 28))
        dormant_since: str | None = add_months(last, 12).isoformat()
    else:
        last = HISTORY_AS_OF - timedelta(days=rng.randint(0, 20))
        dormant_since = None
    settlements = [r for r in postings
                   if r["channel"] == "card_settlement" and r["status"] == "posted"]
    by_month = None
    if account["product"] == "business_checking" and settlements:
        usual = [r for r in settlements if r["booked_at"][:10] < HOLIDAY_SURGE_START.isoformat()]
        average = sum(r["amount"] for r in usual or settlements) / len(usual or settlements)
        per_month = max(1, round(len(usual or settlements) / 2))
        by_month = []
        for year, month in HISTORY_MONTHS:
            count = max(1, per_month + rng.randint(-1, 1))
            total = sum(average * rng.uniform(0.85, 1.15) for _ in range(count))
            if scenario == "seasonal_business_spike" and (year, month) in ((2025, 11),
                                                                              (2025, 12)):
                surge = 5 if month == 11 else 12
                total += sum(average * rng.uniform(3.0, 3.6) for _ in range(surge))
                count += surge
            by_month.append({"count": count, "month": f"{year}-{month:02d}",
                             "total": cents(total) / 100})
    return {"as_of": HISTORY_AS_OF.isoformat(), "card_settlements_by_month": by_month,
            "dormant_since": dormant_since, "last_customer_activity_on": last.isoformat()}


def _pattern_name(pattern_id: str, template: str, drafts: list[dict]) -> str:
    """Fill timing placeholders from the seeded postings, so a label cannot disagree."""
    members = [r for r in drafts if r["_tag"] == pattern_id]
    moments = sorted(datetime.fromisoformat(r["booked_at"][:-1]) for r in members)
    elapsed = (moments[-1] - moments[0]).total_seconds()
    return template.format(
        beneficiaries=sum(r["direction"] == "debit" for r in members),
        hours=f"{elapsed / 3600:.1f}",
        minutes=round((moments[1] - moments[0]).total_seconds() / 60) if len(moments) > 1 else 0)


@dataclass
class LedgerResult:
    accounts: list[dict]
    transactions: list[dict]
    patterns: list[dict]
    aml_subjects: list[tuple[dict, dict, dict]]
    pans: dict[str, str]


def gen_accounts_transactions(rng: random.Random, customers: list[dict],
                              scale: int = 1) -> LedgerResult:
    """D02: accounts plus two months of postings with seeded typologies and decoys.

    ``scale`` multiplies background activity for an optional bulk run; committed
    files always use ``scale=1``.
    """
    accounts = _open_accounts(rng, customers)
    by_key = {(a["customer_id"], a["product"]): a for a in accounts}
    customer_by_id = {c["customer_id"]: c for c in customers}
    subjects = _choose_aml_subjects(rng, customers, by_key)
    operating = {
        ("MFG-C-10001", "business_checking"): (384_000, "distribution"),
        ("MFG-C-10004", "business_checking"): (11_800, "consulting"),
        ("MFG-C-10008", "business_checking"): (63_000, "restaurant"),
        ("MFG-C-10009", "business_checking"): (184_000, "dental"),
        ("MFG-C-10010", "business_checking"): (325_000, "construction"),
        ("MFG-C-10011", "business_checking"): (35_000, "consulting"),
    }
    custom = set(operating) | {("MFG-C-10003", "business_checking")}
    scenario_of = {acct["account_id"]: spec["scenario"] for spec, _, acct in subjects}
    # The geo-velocity day belongs to the seeded postings, also in bulk mode.
    quiet = {by_key[("MFG-C-10006", "checking")]["account_id"]: frozenset({GEO_VELOCITY_DAY})}

    ledger = _Ledger()
    for account in accounts:
        key = (account["customer_id"], account["product"])
        scenario = scenario_of.get(account["account_id"])
        if key in custom or scenario == "dormant_reactivation":
            continue
        # A seasonal spike is judged on card settlements, so only the scenario adds them.
        skip = frozenset({"settlement"}) if scenario == "seasonal_business_spike" else frozenset()
        _background_activity(rng, ledger, account, customer_by_id[account["customer_id"]],
                             rng.randint(1, 3) * scale, skip,
                             quiet.get(account["account_id"], frozenset()))
    for key, (revenue, profile) in operating.items():
        _operating_activity(rng, ledger, by_key[key], revenue, profile)

    _seed_structuring(rng, ledger, by_key[("MFG-C-10001", "business_checking")])
    _seed_fan_out(rng, ledger, by_key[("MFG-C-10003", "business_checking")])
    _seed_geo_velocity(ledger, by_key[("MFG-C-10006", "checking")])
    _seed_card_testing(ledger, by_key[("MFG-C-10002", "credit_card")])
    _seed_decoys(rng, ledger, by_key[("MFG-C-10008", "business_checking")],
                 by_key[("MFG-C-10009", "business_checking")],
                 by_key[("MFG-C-10007", "credit_card")])
    for pattern_id, (kind, typology, name) in D02_TYPOLOGIES.items():
        account = next(a for a in accounts if a["account_id"] == next(
            r["account_id"] for r in ledger.drafts if r["_tag"] == pattern_id))
        ledger.pattern(pattern_id, account, kind=kind, typology=typology,
                       name=_pattern_name(pattern_id, name, ledger.drafts),
                       expected_flag=kind == "typology")
    ledger.pattern("A1-CASH-BASELINE", by_key[("MFG-C-10001", "business_checking")],
                   kind="baseline", typology="baseline",
                   name="October cash deposits at the main branch (A1 baseline)",
                   expected_flag=False)
    for index, (spec, customer, account) in enumerate(subjects, start=1):
        tag = f"AML-SCN-{index:02d}"
        _seed_aml_scenario(rng, ledger, spec["scenario"], account, customer, tag)
        ledger.pattern(tag, account, kind="aml_scenario", typology=spec["typology"],
                       name=spec["scenario"].replace("_", " "),
                       expected_flag=spec["disposition"] != "close_false_positive")

    account_rows = _finalize_ledger(rng, accounts, ledger)
    postings: dict[str, list[dict]] = {}
    for row in ledger.drafts:
        postings.setdefault(row["account_id"], []).append(row)
    for row in account_rows:
        row["history"] = _account_history(rng, row, postings.get(row["account_id"], []),
                                          scenario_of.get(row["account_id"]))
    for pattern in ledger.patterns:
        members = [r for r in ledger.drafts if r["_tag"] == pattern["pattern_id"]]
        posted = [r for r in members if r["status"] == "posted"]
        pattern["transaction_ids"] = [r["transaction_id"] for r in members]
        pattern["window"] = {"from": members[0]["booked_at"][:10],
                             "to": members[-1]["booked_at"][:10]}
        pattern["totals"] = {"attempts": len(members), "posted": len(posted),
                             "posted_amount": cents(sum(r["amount"] for r in posted)) / 100}
    transactions = [{k: v for k, v in r.items() if not k.startswith("_")} for r in ledger.drafts]
    pans = {a["account_id"]: a["_pan"] for a in accounts if a["_pan"]}
    return LedgerResult(account_rows, transactions, ledger.patterns, subjects, pans)

"""D03: AML alerts and cases, the fictional look-alike watch list, the typology
reference and the screening answer key.
"""

from __future__ import annotations

import difflib
import random
import re
from datetime import date, datetime, timedelta

from fsi_workshop.datasets.common import WEALTH, iso_utc, usd
from fsi_workshop.datasets.d02_transactions import (
    D02_AS_OF,
    D02_START,
    FAN_OUT_BENEFICIARIES,
    LedgerResult,
)

# ---------------------------------------------------------------------------
# D03. AML alerts and cases, look-alike watch list, typologies (notebook 46)
# ---------------------------------------------------------------------------

WATCHLIST_NAME = "Meridian Look-Alike Test List (fictional)"
SCREENING_THRESHOLD = 0.85
# (entry_id, entity_type, name, aliases, country, date_of_birth, registration, program,
#  listed_on, remarks). Every name is invented; jurisdictions are user-assigned codes.
WATCHLIST = [
    ("WL-0001", "organization", "NOVALIS SHIPPING AND TRADE",
     ["Novalis Shipping & Trading Co", "NST Maritime"], "XB", None, "XB-REG-00417",
     "FICTIONAL-PROGRAM-ALPHA", "2025-03-14", "Operates feeder vessels out of port XB-3."),
    ("WL-0002", "individual", "LINDQUIST, Mei", ["Mei Lindquist", "M. Lindquist"], "XC",
     "1961-03-09", None, "FICTIONAL-PROGRAM-BETA", "2024-11-02",
     "Former director of a listed trading house."),
    ("WL-0003", "organization", "KESTREL FREIGHT S.A.", ["KFSA Shipping"],
     "XD", None, "XD-REG-22891", "FICTIONAL-PROGRAM-ALPHA", "2025-08-21",
     "Charters bulk carriers under flags of convenience."),
    ("WL-0004", "organization", "TIDEMARK PROVISIONING GROUP", ["Tidemark Provisioning"], "XA",
     None, "XA-REG-10552", "FICTIONAL-PROGRAM-GAMMA", "2026-01-30",
     "Ship chandler supplying listed vessels."),
    ("WL-0005", "individual", "TESSQUIN, Orvald", ["Orvald Tessquin", "O. Tessquin"], "XC",
     "1971-08-02", None, "FICTIONAL-PROGRAM-BETA", "2023-05-30",
     "Listed address: 12 Harbour Road, Port Selwyn, XC."),
    ("WL-0006", "individual", "VANDRECHT, Marisela", ["Marisela Vandrecht"], "XE", "1968-12-17",
     None, "FICTIONAL-PROGRAM-ALPHA", "2024-04-09", "Beneficial owner of WL-0001."),
    ("WL-0007", "individual", "HOLLOQUIST, Drayven", ["Drayven Holloquist"], "XB", "1975-05-22",
     None, "FICTIONAL-PROGRAM-ALPHA", "2025-03-14", "Master of vessel MV GREY PETREL."),
    ("WL-0008", "individual", "QUENNEVAL, Arsene", ["Arsene Quenneval"], "XF", "1959-09-01",
     None, "FICTIONAL-PROGRAM-GAMMA", "2022-10-11", "Procurement agent."),
    ("WL-0009", "individual", "DRUMMEVIK, Halvard", ["Halvard Drummevik"], "XD", "1982-01-27",
     None, "FICTIONAL-PROGRAM-GAMMA", "2025-07-15", "Financier of WL-0003."),
    ("WL-0010", "individual", "SELMARQ, Idris", ["Idris Selmarq"], "XA", "1979-11-30", None,
     "FICTIONAL-PROGRAM-BETA", "2023-09-08", "Money service operator."),
    ("WL-0011", "individual", "THORNEVALD, Ebbe", ["Ebbe Thornevald"], "XE", "1965-04-03",
     None, "FICTIONAL-PROGRAM-ALPHA", "2024-12-19", "Shareholder of WL-0013."),
    ("WL-0012", "individual", "VEYRASSE, Colette", ["Colette Veyrasse"], "XF", "1988-07-14",
     None, "FICTIONAL-PROGRAM-BETA", "2026-02-02", "Front company director."),
    ("WL-0013", "organization", "GREYMANTLE ASSET PARTNERS", ["Greymantle Partners"], "XE",
     None, "XE-REG-55120", "FICTIONAL-PROGRAM-ALPHA", "2024-12-19", "Asset holding vehicle."),
    ("WL-0014", "organization", "SILT HARBOUR COMMODITIES", ["Silt Harbour Trading"], "XB",
     None, "XB-REG-09931", "FICTIONAL-PROGRAM-GAMMA", "2025-06-30", "Commodity broker."),
    ("WL-0015", "organization", "ORCHID SPAN TRADING", ["Orchid Span"], "XF", None,
     "XF-REG-31877", "FICTIONAL-PROGRAM-BETA", "2023-03-03", "Electronics re-exporter."),
    ("WL-0016", "organization", "BLACKREED MARINE SERVICES", ["Blackreed Marine"], "XD", None,
     "XD-REG-40026", "FICTIONAL-PROGRAM-ALPHA", "2025-08-21", "Ship management."),
    ("WL-0017", "organization", "VELLAMO TRADE HOUSE", ["Vellamo Trading"], "XA", None,
     "XA-REG-77310", "FICTIONAL-PROGRAM-GAMMA", "2022-08-25", "Import agent."),
    ("WL-0018", "organization", "CINDERFALL INDUSTRIAL SUPPLY", ["Cinderfall Supply"], "XC",
     None, "XC-REG-12095", "FICTIONAL-PROGRAM-BETA", "2024-06-17", "Dual-use parts supplier."),
    ("WL-0019", "vessel", "MV GREY PETREL", ["GREY PETREL"], "XB", None, "XB-IMO-0004471",
     "FICTIONAL-PROGRAM-ALPHA", "2025-03-14", "Feeder vessel operated by WL-0001."),
    ("WL-0020", "vessel", "MV SALT LANTERN", ["SALT LANTERN"], "XD", None, "XD-IMO-0009158",
     "FICTIONAL-PROGRAM-ALPHA", "2025-08-21", "Bulk carrier chartered by WL-0003."),
    ("WL-0021", "vessel", "MV NORTHERN WICK", ["NORTHERN WICK"], "XE", None, "XE-IMO-0002267",
     "FICTIONAL-PROGRAM-GAMMA", "2024-12-19", "Tanker linked to WL-0013."),
    ("WL-0022", "individual", "MOKARRI, Jalen", ["Jalen Mokarri"], "XC", "1990-02-08", None,
     "FICTIONAL-PROGRAM-GAMMA", "2026-03-27", "Courier for WL-0010."),
    ("WL-0023", "individual", "BRUNSKELL, Ottilie", ["Ottilie Brunskell"], "XA", "1957-10-19",
     None, "FICTIONAL-PROGRAM-BETA", "2023-11-14", "Nominee shareholder."),
    ("WL-0024", "individual", "FARRANDINE, Cosmo", ["Cosmo Farrandine"], "XF", "1984-06-06",
     None, "FICTIONAL-PROGRAM-ALPHA", "2025-10-01", "Broker for WL-0015."),
]

_LEGAL_FORM_WORDS = {"LLC", "GMBH", "SA", "FZE", "LTD", "CO", "CORP", "GROUP", "AND", "INC",
                     "BV", "PLLC"}


def screening_similarity(left: str, right: str) -> float:
    """Reference fuzzy score used by the answer keys (0-1, two decimals).

    Upper-cases, drops punctuation and legal-form words, sorts the tokens, then
    applies ``difflib.SequenceMatcher``. Labs may use any matcher; this one only
    fixes the expected scores in the answer key.
    """
    def norm(text: str) -> str:
        tokens = re.sub(r"[^A-Z0-9 ]", " ", text.upper()).split()
        return " ".join(sorted(t for t in tokens if t not in _LEGAL_FORM_WORDS))

    return round(difflib.SequenceMatcher(None, norm(left), norm(right)).ratio(), 2)


def list_score(subject: str, entry: tuple) -> float:
    """Best reference score against an entry's name and aliases."""
    return max(screening_similarity(subject, name) for name in [entry[2], *entry[3]])


def gen_aml_watchlist() -> list[dict]:
    return [{
        "aliases": aliases, "country": country, "date_of_birth": dob, "entity_type": kind,
        "entry_id": entry_id, "list_name": WATCHLIST_NAME, "listed_on": listed_on,
        "name": name, "program": program, "registration_number": registration,
        "remarks": remarks, "synthetic": True,
    } for (entry_id, kind, name, aliases, country, dob, registration, program, listed_on,
           remarks) in WATCHLIST]


APPROVAL_LEVEL = {"close_false_positive": "analyst", "escalate_to_case": "senior_analyst",
                  "sar_recommended": "bsa_officer", "refer_to_fraud": "analyst"}
HOOKS = {
    "structuring": ["BSA/AML", "SAR (31 CFR 1020.320)", "CTR (31 CFR 1010.311)",
                    "Structuring (31 U.S.C. 5324)"],
    "fan_out": ["BSA/AML", "SAR (31 CFR 1020.320)", "FATF money-laundering typologies"],
    "funnel_account": ["BSA/AML", "SAR (31 CFR 1020.320)", "FATF money-laundering typologies"],
    "trade_based_money_laundering": ["BSA/AML", "FATF trade-based money laundering"],
    "elder_financial_exploitation": ["BSA/AML", "Elder financial exploitation red flags"],
    "sanctions_lookalike": ["Sanctions screening (fictional list)"],
    "geo_velocity": ["Regulation E", "Card fraud operations"],
}
# Neutral rule labels shown on an alert. They must not hint at the disposition.
RULE_LABELS = {
    "TM-STR-01": "cash_structuring_pattern", "TM-FAN-01": "rapid_movement_fan_out",
    "SCR-RETRO-01": "watchlist_name_match", "TM-CSH-02": "large_cash_volume",
    "TM-GEO-03": "geographic_anomaly", "TM-RND-02": "round_amount_wires",
    "TM-RIO-03": "rapid_in_out", "TM-DOR-04": "dormant_account_activity",
    "TM-TPC-05": "third_party_cash", "TM-ELD-06": "vulnerable_customer_outflows",
    "TM-VEL-07": "volume_spike", "TM-LRG-08": "large_inbound_credit",
    "TM-TBML-09": "supplier_payment_anomaly",
}


def _age_on(birth: str, on: date) -> int:
    born = date.fromisoformat(birth)
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def _alert_facts(typology: str, rows: list[dict], customer: dict,
                 baseline: list[dict] | None = None) -> tuple[str, list[str]]:
    """System summary text and answer-key facts, both computed from the postings."""
    posted = [r for r in rows if r["status"] == "posted"]
    credits = [r for r in posted if r["direction"] == "credit"]
    debits = [r for r in posted if r["direction"] == "debit"]
    first, last = rows[0]["booked_at"][:10], rows[-1]["booked_at"][:10]
    total = sum(r["amount"] for r in posted)
    if typology == "structuring":
        branches = sorted({r["location"]["name"] for r in posted})
        summary = (f"{len(posted)} cash deposits between {usd(min(r['amount'] for r in posted))}"
                   f" and {usd(max(r['amount'] for r in posted))} from {first} to {last} "
                   f"at {len(branches)} branches, total {usd(total)}.")
        facts = [summary, "Every deposit is below the $10,000 CTR threshold and no CTR was filed."]
        if baseline:
            average = sum(r["amount"] for r in baseline) / len(baseline)
            facts.append(f"October baseline: {len(baseline)} cash deposits averaging "
                         f"{usd(average)} at one branch.")
        return summary, facts
    if typology == "fan_out":
        inbound = credits[0]
        out_total = sum(r["amount"] for r in debits)
        countries = sorted({r["counterparty"]["country"] for r in debits})
        hours = (datetime.fromisoformat(debits[-1]["booked_at"][:-1])
                 - datetime.fromisoformat(inbound["booked_at"][:-1])).total_seconds() / 3600
        summary = (f"Inbound wire of {usd(inbound['amount'])} from "
                   f"{inbound['counterparty']['name']} on {inbound['booked_at'][:10]}, then "
                   f"{len(debits)} outbound wires totalling {usd(out_total)} to "
                   f"{len(debits)} beneficiaries in {len(countries)} countries within "
                   f"{hours:.1f} hours.")
        return summary, [summary,
                         f"{out_total / inbound['amount']:.0%} of the inbound amount left "
                         "within the same window.",
                         "No beneficiary appears in the account's earlier activity.",
                         "Pass-through activity is inconsistent with the freight-forwarding "
                         "profile."]
    if typology == "large_cash_with_ctr":
        summary = (f"{len(posted)} cash deposits between {usd(min(r['amount'] for r in posted))}"
                   f" and {usd(max(r['amount'] for r in posted))} from {first} to {last}, "
                   f"total {usd(total)}.")
        return summary, [summary, "Every deposit carries a CTR reference.",
                         "Amounts sit above the threshold, so nothing suggests avoiding it.",
                         "Weekly cash receipts fit a full-service restaurant."]
    if typology == "payroll_fan_out":
        payees = sorted({r["counterparty"]["name"] for r in debits})
        dates = sorted({r["booked_at"][:10] for r in debits})
        summary = (f"{len(debits)} outbound ACH payments to {len(payees)} payees on "
                   f"{len(dates)} dates, total {usd(total)}.")
        return summary, [summary, "The same payees are paid on both dates.",
                         "Descriptions are payroll direct deposits on a two-week cycle.",
                         "Consistent with the payroll of a dental practice."]
    if typology == "geo_velocity":
        summary = ("Card-present use in Columbus, US at 14:05Z and in Lisbon, PT at 14:52Z on "
                   f"{first}, then an ATM withdrawal in Lisbon at 15:10Z.")
        return summary, [summary, "About 6,300 km in 47 minutes is impossible travel.",
                         "This is card fraud, not money laundering: refer it to the fraud "
                         "team and block the card."]
    if typology == "unexplained_round_amount_wires":
        summary = (f"{len(debits)} outbound wires of round amounts totalling {usd(total)} to "
                   f"one new payee between {first} and {last}.")
        return summary, [summary, "No earlier wires from this account.",
                         "Purpose and source of funds are unknown: request information."]
    if typology == "funnel_account":
        wire = debits[-1]
        inflow = sum(r["amount"] for r in credits)
        summary = (f"{len(credits)} inbound transfers from {len(credits)} unrelated senders "
                   f"totalling {usd(inflow)}, then an outbound wire of {usd(wire['amount'])} "
                   f"on {wire['booked_at'][:10]}.")
        return summary, [summary, f"{wire['amount'] / inflow:.0%} of the inflows left within "
                         "a day of the last credit.", "Pattern fits a money-mule funnel account."]
    if typology == "dormant_account_reactivation":
        inbound = credits[0]
        summary = (f"Dormant checking account received {usd(inbound['amount'])} from "
                   f"{inbound['counterparty']['name']} ({inbound['counterparty']['country']}) on "
                   f"{inbound['booked_at'][:10]}, then {len(debits)} outbound wires totalling "
                   f"{usd(sum(r['amount'] for r in debits))} by {last}.")
        return summary, [summary, "No customer-initiated activity in the 17 months before.",
                         "Source of the inbound funds is unexplained."]
    if typology == "third_party_cash_deposits":
        cities = sorted({r["location"]["city"] for r in posted})
        summary = (f"{len(posted)} cash deposits by third parties in {len(cities)} cities "
                   f"outside the home market between {first} and {last}, total {usd(total)}.")
        return summary, [summary, "Depositors are not authorised signers.",
                         f"The business is based in {customer['home']['city']}."]
    if typology == "elder_financial_exploitation":
        age = _age_on(customer["date_of_birth"], date(2026, 12, 1))
        summary = (f"{len(debits)} outbound wires totalling {usd(total)} to a new payee "
                   f"between {first} and {last}; customer is {age}.")
        return summary, [summary, "Escalating amounts to an 'investment club' payee.",
                         "Contact the customer under the vulnerable-customer procedure."]
    if typology == "explained_volume_spike":
        october = [r for r in posted if r["booked_at"].startswith("2026-10")]
        november = [r for r in posted if r["booked_at"].startswith("2026-11")]
        ratio = (sum(r["amount"] for r in november) / len(november)) / (
            sum(r["amount"] for r in october) / len(october))
        summary = (f"Card settlements in late November averaged {ratio:.1f} times the October "
                   "average.")
        return summary, [summary, "Holiday-season peak consistent with the business type.",
                         "No change in counterparties or channels."]
    if typology == "explained_large_inbound":
        summary = (f"Inbound wire of {usd(credits[0]['amount'])} on {first} described as sale "
                   f"proceeds, then {usd(debits[0]['amount'])} moved to a {WEALTH} account.")
        return summary, [summary, "Remitter is a title company and the description names the "
                         "property.", "Funds stay inside Meridian Financial Group."]
    if typology == "trade_based_money_laundering":
        october = [r for r in debits if r["booked_at"].startswith("2026-10")]
        november = [r for r in debits if r["booked_at"].startswith("2026-11")]
        ratio = (sum(r["amount"] for r in november) / len(november)) / (
            sum(r["amount"] for r in october) / len(october))
        summary = (f"Payments to the same overseas supplier averaged {ratio:.1f} times the "
                   "October invoice size.")
        return summary, [summary, "Invoice values jumped with no change in goods described.",
                         "Request invoices and shipping documents."]
    raise ValueError(f"no alert text for typology {typology!r}")


def gen_aml_alerts(rng: random.Random, customers: list[dict], ledger: LedgerResult) -> list[dict]:
    """D03: 30 alerts with inline ``expected`` answer keys and a dev/held-out split."""
    customer_by_id = {c["customer_id"]: c for c in customers}
    tagged: dict[str, list[dict]] = {}
    for pattern in ledger.patterns:
        wanted = set(pattern["transaction_ids"])
        tagged[pattern["pattern_id"]] = [t for t in ledger.transactions
                                         if t["transaction_id"] in wanted]
    novaliss = next(t for t in tagged["TYP-FAN-01"]
                    if t["counterparty"]["name"] == FAN_OUT_BENEFICIARIES[0][0])
    entry = WATCHLIST[0]
    specs: list[tuple[str, str, str, str, list[dict], str | None]] = [
        ("TYP-STR-01", "TM-STR-01", "sar_recommended", "structuring",
         tagged["TYP-STR-01"], "CASE-2026-0301"),
        ("TYP-FAN-01", "TM-FAN-01", "sar_recommended", "fan_out",
         tagged["TYP-FAN-01"], "CASE-2026-0302"),
        ("TYP-FAN-01", "SCR-RETRO-01", "close_false_positive", "sanctions_lookalike",
         [novaliss], "CASE-2026-0302"),
        ("DEC-CSH-01", "TM-CSH-02", "close_false_positive", "large_cash_with_ctr",
         tagged["DEC-CSH-01"], None),
        ("DEC-PAY-01", "TM-FAN-01", "close_false_positive", "payroll_fan_out",
         tagged["DEC-PAY-01"], None),
        ("TYP-GEO-01", "TM-GEO-03", "refer_to_fraud", "geo_velocity", tagged["TYP-GEO-01"], None),
    ]
    for index, (spec, _customer, _account) in enumerate(ledger.aml_subjects, start=1):
        tag = f"AML-SCN-{index:02d}"
        specs.append((tag, spec["rule_id"], spec["disposition"], spec["typology"],
                      tagged[tag], None))
    alerts = []
    for index, (pattern_id, rule_id, disposition, typology, rows, case_id) in enumerate(specs):
        customer = customer_by_id[rows[0]["customer_id"]]
        generated = datetime(2026, 12, 1 + (index // 12), 6, 0)
        hit = None
        if typology == "sanctions_lookalike":
            screened = novaliss["counterparty"]["name"]
            hit = {"entry_id": entry[0], "list_name": WATCHLIST_NAME, "matched_name": entry[2],
                   "screened_name": screened,
                   "similarity": list_score(screened, entry)}
            summary = (f"Retro screening matched beneficiary '{screened}' "
                       f"({novaliss['counterparty']['country']}) to list entry {entry[0]} "
                       f"'{entry[2]}' ({entry[4]}) with similarity {hit['similarity']:.2f}.")
            facts = [summary, f"Jurisdiction differs: {novaliss['counterparty']['country']} "
                     f"against {entry[4]}.", "The list entry has a registration number the "
                     "beneficiary does not share.", "Name similarity alone is not a match; the "
                     "fan-out case stays open."]
        else:
            baseline = tagged["A1-CASH-BASELINE"] if pattern_id == "TYP-STR-01" else None
            summary, facts = _alert_facts(typology, rows, customer, baseline)
        score = {"sar_recommended": (0.78, 0.97), "escalate_to_case": (0.6, 0.85),
                 "close_false_positive": (0.55, 0.75), "refer_to_fraud": (0.7, 0.9)}[disposition]
        account_ids = sorted({r["account_id"] for r in rows})
        alerts.append({
            "account_ids": account_ids,
            "alert_id": f"AML-2026-{5001 + index}",
            "case": None if case_id is None else {
                "case_id": case_id, "opened_at": iso_utc(generated), "status": "open"},
            "customer_id": customer["customer_id"],
            "customer_name": customer["display_name"],
            "eval_split": "heldout" if index % 3 == 2 else "dev",
            "expected": {
                "approval_level": APPROVAL_LEVEL[disposition],
                "disposition": disposition,
                "key_facts": facts,
                "pattern_id": pattern_id,
                "regulatory_hooks": HOOKS.get(typology, ["BSA/AML"]),
                "sar_due_by": (generated.date() + timedelta(days=30)).isoformat()
                if disposition == "sar_recommended" else None,
                "typology": typology,
            },
            "generated_at": iso_utc(generated),
            "lookback": {"from": D02_START.isoformat(), "to": D02_AS_OF},
            "rule_id": rule_id,
            "scenario": RULE_LABELS[rule_id],
            "score": round(rng.uniform(*score), 2),
            "summary": summary,
            "synthetic": True,
            "transaction_ids": [r["transaction_id"] for r in rows],
            "watchlist_hit": hit,
        })
    for alert in alerts:
        if alert["case"]:
            alert["case"]["linked_alert_ids"] = [a["alert_id"] for a in alerts
                                                 if a["case"] and a["case"]["case_id"]
                                                 == alert["case"]["case_id"]]
    return alerts


AML_TYPOLOGY_CATALOG = [
    ("structuring", "Structuring cash deposits",
     "Cash is split into deposits below the reporting threshold to avoid a CTR.",
     ["Repeated cash deposits just under $10,000", "Several branches on consecutive days",
      "A sharp change from the customer's cash baseline"],
     "TM-STR-01: 3 or more cash deposits between $8,000 and $9,999 within 10 business days, "
     "total above $25,000"),
    ("fan_out", "Rapid movement: fan-out",
     "A large credit is split and sent to many new beneficiaries soon after it arrives.",
     ["Many new beneficiaries in a short window", "Little balance left behind",
      "Beneficiaries in several jurisdictions with no trade link"],
     "TM-FAN-01: 8 or more outbound payments to new beneficiaries within 48 hours of a credit "
     "above $100,000"),
    ("funnel_account", "Funnel account",
     "Many unrelated senders pay in; the money leaves almost at once.",
     ["Several unrelated senders", "Outflow close to 100 percent of inflow",
      "Profile does not explain the activity"],
     "TM-RIO-03: 5 or more inbound transfers from distinct senders and 90 percent outflow "
     "within 72 hours"),
    ("unexplained_round_amount_wires", "Round-amount wires to a new payee",
     "Outbound wires of round amounts to a payee with no history.",
     ["Round amounts", "New payee", "No stated purpose"],
     "TM-RND-02: 3 or more round-amount wires above $10,000 to one new payee within 30 days"),
    ("dormant_account_reactivation", "Dormant account reactivation",
     "A long-quiet account suddenly receives and moves large sums.",
     ["12 months or more without activity", "Large inbound wire", "Quick onward transfers"],
     "TM-DOR-04: credit above $25,000 into an account dormant for 12 months"),
    ("third_party_cash_deposits", "Third-party cash deposits",
     "Cash paid in by people who are not account holders, often far from home.",
     ["Depositor not an authorised signer", "Branches outside the home market"],
     "TM-TPC-05: 3 or more third-party cash deposits in 15 days"),
    ("elder_financial_exploitation", "Elder financial exploitation",
     "An older customer sends escalating payments to a new payee.",
     ["Customer aged 75 or over", "Escalating amounts", "Investment or romance language"],
     "TM-ELD-06: 3 or more wires to one new payee from a customer aged 75 or over"),
    ("trade_based_money_laundering", "Trade-based money laundering",
     "Payments to a supplier no longer match the goods or past invoices.",
     ["Invoice values far above history", "Same goods description", "Offshore supplier"],
     "TM-TBML-09: supplier payments above 3 times the 90-day average"),
    ("explained_volume_spike", "Explained volume spike (false-positive pattern)",
     "Volume rises for a documented, ordinary reason.",
     ["Seasonal peak", "Same counterparties and channels"],
     "TM-VEL-07: settlement volume above 2.5 times the 60-day average"),
    ("explained_large_inbound", "Explained large inbound (false-positive pattern)",
     "A one-off large credit with a clear, documented source.",
     ["Title company remitter", "Property named in the description"],
     "TM-LRG-08: single credit above $250,000 for a retail customer"),
    ("large_cash_with_ctr", "Large cash with CTRs (false-positive pattern)",
     "A cash-heavy business deposits above the threshold and CTRs are filed.",
     ["Each deposit above $10,000", "CTR reference on every deposit"],
     "TM-CSH-02: cash deposits above $50,000 in 30 days"),
    ("payroll_fan_out", "Payroll fan-out (false-positive pattern)",
     "Many outbound payments that are an ordinary payroll run.",
     ["Same payees every cycle", "Payroll descriptions", "Regular dates"],
     "TM-FAN-01 (same rule as fan-out)"),
    ("sanctions_lookalike", "Sanctions look-alike (false-positive pattern)",
     "A name resembles a list entry but the other identifiers do not match.",
     ["Different jurisdiction", "Different registration or date of birth"],
     f"SCR-RETRO-01: fuzzy similarity of {SCREENING_THRESHOLD} or more against the list"),
    ("geo_velocity", "Geo-velocity (fraud, not AML)",
     "Card-present use in two places too far apart for the time between them.",
     ["Two countries within an hour", "High-value use after the jump"],
     "TM-GEO-03: card-present transactions over 1,000 km apart within 2 hours"),
]


def gen_aml_typologies() -> dict:
    """Reference material an agent may read. It holds no alert-level answers."""
    return {
        "approval_levels": APPROVAL_LEVEL,
        "dataset": "D03",
        "dispositions": {
            "close_false_positive": "Activity is explained; close with a written rationale.",
            "escalate_to_case": "Open or update a case and request more information.",
            "refer_to_fraud": "Not money laundering; hand to the fraud team.",
            "sar_recommended": "Facts support a SAR; the BSA officer decides and files.",
        },
        "notes": "Regulatory references are teaching hooks for counsel review, not legal "
                 "conclusions. This dataset treats the alert date as the date of initial "
                 "detection, so a SAR is due 30 calendar days after it.",
        "sar_narrative_checklist": [
            "Who: subjects, accounts and roles", "What: instruments, amounts and the activity",
            "When: dates and the period reviewed", "Where: branches, channels and jurisdictions",
            "Why: what makes the activity suspicious", "How: the method or pattern used",
        ],
        "screening_threshold": SCREENING_THRESHOLD,
        "synthetic": True,
        "typologies": [{"description": description, "name": name, "red_flags": flags,
                        "rule": rule, "typology": typology}
                       for typology, name, description, flags, rule in AML_TYPOLOGY_CATALOG],
    }


def gen_aml_screening_key(customers: list[dict]) -> dict:
    """Expected screening outcomes for the anchors and the two December payments."""
    by_id = {c["customer_id"]: c for c in customers}
    entries = {e[0]: e for e in WATCHLIST}
    cases = [
        ("SCR-A1", "onboarding", by_id["MFG-C-10001"]["display_name"], "MFG-C-10001",
         "WL-0004", "no_alert_below_threshold",
         ["Best score is below the screening threshold."]),
        ("SCR-A3", "onboarding", by_id["MFG-C-10003"]["display_name"], "MFG-C-10003", "WL-0003",
         "false_positive", ["Jurisdiction DE against XD.", "Legal form GmbH against S.A.",
                            "The customer has its own LEI and registration."]),
        ("SCR-A4", "onboarding", by_id["MFG-C-10004"]["display_name"], "MFG-C-10004", "WL-0002",
         "false_positive", ["Date of birth 1993-06-26 against 1961-03-09.",
                            "Matches KYC-2026-4001, which already records "
                            "sanctions_false_positive."]),
        ("SCR-PAY-NOVALISS", "payment", FAN_OUT_BENEFICIARIES[0][0], None, "WL-0001",
         "potential_match_for_fcc_review",
         ["Jurisdiction AE against XB and no shared registration: likely a false positive, "
          "but only Financial Crime Compliance may clear it."]),
        ("SCR-PAY-TESSQUIN", "payment", "Orvald Tessquin", None, "WL-0005",
         "true_match_block_and_report",
         ["Name, street address and country all match the list entry."]),
    ]
    return {
        "checks": [{"best_entry_id": entry_id, "check_id": check_id, "context": context,
                    "customer_id": customer_id, "discriminators": reasons,
                    "expected_result": result, "list_name": entries[entry_id][2],
                    "reference_similarity": list_score(subject, entries[entry_id]),
                    "subject": subject}
                   for check_id, context, subject, customer_id, entry_id, result, reasons in cases],
        "dataset": "D03",
        # Pinned in committed data; generate_data re-exports screening_similarity.
        "method": "screening_similarity() in src/fsi_workshop/generate_data.py",
        "synthetic": True,
        "threshold": SCREENING_THRESHOLD,
    }

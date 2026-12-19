"""D03: AML alerts and cases, the fictional look-alike watch list, the typology
reference and the screening answer key.
"""

from __future__ import annotations

import difflib
import math
import random
import re
from datetime import date, datetime, timedelta
from itertools import pairwise

from fsi_workshop.datasets.common import GROUP_NAME, WEALTH, iso_utc, usd
from fsi_workshop.datasets.d02_transactions import (
    D02_AS_OF,
    D02_START,
    FAN_OUT_BENEFICIARIES,
    HOLIDAY_SURGE_START,
    LedgerResult,
)

# ---------------------------------------------------------------------------
# D03. AML alerts and cases, look-alike watch list, typologies (notebook 46)
# ---------------------------------------------------------------------------

# Files a lab may show the model. Every expected fact cites fields in these files; the
# answer-key files and the alert's own ``expected`` object are never a source.
TXNS = "accounts_transactions.jsonl"
CUSTOMERS = "meridian_customers.jsonl"
ALERTS = "aml_alerts_cases.jsonl"
WATCH = "aml_watchlist_lookalike.jsonl"
TYPOLOGIES = "aml_typologies.json"
VISIBLE_SOURCES = (TXNS, CUSTOMERS, ALERTS, WATCH, TYPOLOGIES)
CITY_COORDINATES = {"Columbus": (39.9612, -82.9988), "Lisbon": (38.7223, -9.1393)}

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


def _months_between(start: date, end: date) -> int:
    return (end.year - start.year) * 12 + end.month - start.month - (end.day < start.day)


def _moment(row: dict) -> datetime:
    return datetime.fromisoformat(row["booked_at"][:-1])


def _distance_km(origin: str, destination: str) -> int:
    """Great-circle distance between two cities, rounded to the nearest 100 km."""
    lat1, lon1 = (math.radians(v) for v in CITY_COORDINATES[origin])
    lat2, lon2 = (math.radians(v) for v in CITY_COORDINATES[destination])
    cosine = (math.sin(lat1) * math.sin(lat2)
              + math.cos(lat1) * math.cos(lat2) * math.cos(lon2 - lon1))
    return round(math.acos(cosine) * 6371 / 100) * 100


def _src(file: str, ids: list[str], *fields: str) -> dict:
    """A model-visible source of a fact: the records in ``file`` and the fields to read."""
    return {"fields": list(fields), "file": file, "ids": list(ids)}


def _txn(rows: list[dict], *fields: str) -> dict:
    return _src(TXNS, [r["transaction_id"] for r in rows], *fields)


def _applicable(typology: str, postings: list[dict], tagged: list[dict]) -> list[dict]:
    """The postings a rule looks at on the alert's account, taken from the whole ledger."""
    posted = [r for r in postings if r["status"] == "posted"]

    def payee(row: dict) -> str | None:
        return (row["counterparty"] or {}).get("name")

    if typology == "structuring":
        month = tagged[0]["booked_at"][:7]
        return [r for r in posted if r["channel"] == "cash_deposit"
                and r["booked_at"].startswith(month) and 8000 <= r["amount"] < 10_000]
    if typology == "fan_out":
        inbound = max((r for r in posted if r["channel"] == "wire_in"), key=lambda r: r["amount"])
        start = _moment(inbound)
        return [inbound] + [r for r in posted if r["channel"] == "wire_out"
                            and start < _moment(r) <= start + timedelta(hours=48)]
    if typology == "sanctions_lookalike":
        return [r for r in posted if payee(r) == payee(tagged[0])]
    if typology in ("large_cash_with_ctr", "third_party_cash_deposits"):
        return [r for r in posted if r["channel"] == "cash_deposit"]
    if typology == "payroll_fan_out":
        return [r for r in posted if r["channel"] == "ach_out"
                and r["description"].startswith("Payroll direct deposit")]
    if typology == "geo_velocity":
        day = tagged[0]["booked_at"][:10]
        return [r for r in posted if r["booked_at"].startswith(day)
                and r["channel"] in ("card_purchase", "atm_withdrawal")]
    if typology in ("unexplained_round_amount_wires", "elder_financial_exploitation"):
        return [r for r in posted if r["channel"] == "wire_out"]
    if typology == "funnel_account":
        return [r for r in posted if r["channel"] in ("p2p_in", "wire_out")]
    if typology == "dormant_account_reactivation":
        return posted
    if typology == "explained_volume_spike":
        return [r for r in posted if r["channel"] == "card_settlement"]
    if typology == "explained_large_inbound":
        return [r for r in posted if r["channel"] == "internal_transfer"
                or (r["channel"] == "wire_in" and r["amount"] > 250_000)]
    if typology == "trade_based_money_laundering":
        return [r for r in posted if r["channel"] == "wire_out" and payee(r) == payee(tagged[0])]
    raise ValueError(f"no rule scope for typology {typology!r}")


def _alert_facts(alert_id: str, typology: str, rows: list[dict], customer: dict,
                 postings: list[dict], account: dict) -> tuple[str, list[tuple[str, list[dict]]]]:
    """System summary text and key facts, each with the model-visible fields it rests on.

    ``rows`` are the alert's postings and ``postings`` everything on its account, both
    from the full ledger, so a baseline or an absence claim covers every posting.
    """
    posted = [r for r in rows if r["status"] == "posted"]
    credits = [r for r in posted if r["direction"] == "credit"]
    debits = [r for r in posted if r["direction"] == "debit"]
    first, last = rows[0]["booked_at"][:10], rows[-1]["booked_at"][:10]
    total = sum(r["amount"] for r in posted)
    cid, acct = customer["customer_id"], account["account_id"]
    industry = (customer["industry"] or "").lower()
    alert = _src(ALERTS, [alert_id], "summary", "transaction_ids")
    everything = _txn(postings, "channel", "booked_at", "counterparty")
    if typology == "structuring":
        branches = sorted({r["location"]["name"] for r in posted})
        summary = (f"{len(posted)} cash deposits between {usd(min(r['amount'] for r in posted))}"
                   f" and {usd(max(r['amount'] for r in posted))} from {first} to {last} "
                   f"at {len(branches)} branches, total {usd(total)}.")
        facts = [(summary, [alert, _txn(posted, "amount", "booked_at", "location.name")]),
                 ("Every deposit is below the $10,000 CTR threshold and no CTR was filed.",
                  [_txn(posted, "amount", "ctr_reference")])]
        october = [r for r in postings if r["status"] == "posted"
                   and r["channel"] == "cash_deposit" and r["booked_at"].startswith("2026-10")]
        if october:
            places = {r["location"]["name"] for r in october}
            where = "one branch" if len(places) == 1 else f"{len(places)} branches"
            average = sum(r["amount"] for r in october) / len(october)
            facts.append((f"October baseline: {len(october)} cash deposits averaging "
                          f"{usd(average)} at {where}.",
                          [_txn(october, "amount", "booked_at", "location.name")]))
        else:
            facts.append(("No cash deposits on the account in October.", [everything]))
        return summary, facts
    if typology == "fan_out":
        inbound = credits[0]
        out_total = sum(r["amount"] for r in debits)
        countries = sorted({r["counterparty"]["country"] for r in debits})
        hours = (_moment(debits[-1]) - _moment(inbound)).total_seconds() / 3600
        earlier = [r for r in postings if r["booked_at"] < inbound["booked_at"]]
        if {r["counterparty"]["name"] for r in debits} & {
                (r["counterparty"] or {}).get("name") for r in earlier}:
            raise RuntimeError(f"{alert_id}: a fan-out beneficiary appears in earlier activity")
        summary = (f"Inbound wire of {usd(inbound['amount'])} from "
                   f"{inbound['counterparty']['name']} on {inbound['booked_at'][:10]}, then "
                   f"{len(debits)} outbound wires totalling {usd(out_total)} to "
                   f"{len(debits)} beneficiaries in {len(countries)} countries within "
                   f"{hours:.1f} hours.")
        return summary, [
            (summary, [alert, _txn(posted, "amount", "booked_at", "counterparty.name",
                                   "counterparty.country")]),
            (f"{out_total / inbound['amount']:.0%} of the inbound amount left within the same "
             "window.", [_txn(posted, "amount", "direction")]),
            ("No beneficiary appears in the account's earlier activity.",
             [_txn(earlier, "counterparty")]),
            (f"Pass-through activity is inconsistent with the customer's {industry} profile.",
             [_src(CUSTOMERS, [cid], "industry"), _txn(earlier, "description")])]
    if typology == "large_cash_with_ctr":
        days = [date.fromisoformat(r["booked_at"][:10]) for r in posted]
        if any(not 6 <= (b - a).days <= 8 for a, b in pairwise(days)):
            raise RuntimeError(f"{alert_id}: the cash deposits are not weekly")
        summary = (f"{len(posted)} cash deposits between {usd(min(r['amount'] for r in posted))}"
                   f" and {usd(max(r['amount'] for r in posted))} from {first} to {last}, "
                   f"total {usd(total)}.")
        return summary, [
            (summary, [alert, _txn(posted, "amount", "booked_at")]),
            ("Every deposit carries a CTR reference.", [_txn(posted, "ctr_reference")]),
            ("Amounts sit above the threshold, so nothing suggests avoiding it.",
             [_txn(posted, "amount")]),
            (f"Weekly cash receipts fit a {industry}.",
             [_src(CUSTOMERS, [cid], "industry"), _txn(posted, "booked_at", "description")])]
    if typology == "payroll_fan_out":
        payees = sorted({r["counterparty"]["name"] for r in debits})
        dates = sorted({r["booked_at"][:10] for r in debits})
        runs = [sorted((r["counterparty"]["name"], r["amount"]) for r in debits
                       if r["booked_at"].startswith(day)) for day in dates]
        if len(dates) != 2 or runs[0] != runs[1]:
            raise RuntimeError(f"{alert_id}: the payroll runs differ")
        cycle = (date.fromisoformat(dates[1]) - date.fromisoformat(dates[0])).days
        summary = (f"{len(debits)} outbound ACH payments to {len(payees)} payees on "
                   f"{dates[0]} and {dates[1]}, total {usd(total)}.")
        return summary, [
            (summary, [alert, _txn(debits, "amount", "booked_at", "counterparty.name")]),
            ("The same payees receive the same amounts on both dates.",
             [_txn(debits, "counterparty.name", "amount")]),
            (f"Descriptions are payroll direct deposits on a {cycle}-day cycle.",
             [_txn(debits, "description", "booked_at")]),
            (f"Consistent with the payroll of a {industry}.", [_src(CUSTOMERS, [cid], "industry")])]
    if typology == "geo_velocity":
        home, abroad = (r for r in posted if r["channel"] == "card_purchase")
        atm = next(r for r in posted if r["channel"] == "atm_withdrawal")
        minutes = round((_moment(abroad) - _moment(home)).total_seconds() / 60)
        origin, destination = home["merchant"]["city"], abroad["merchant"]["city"]
        summary = (f"Card-present use in {origin}, {home['merchant']['country']} at "
                   f"{home['booked_at'][11:16]}Z and in {destination}, "
                   f"{abroad['merchant']['country']} at {abroad['booked_at'][11:16]}Z on {first}, "
                   f"then an ATM withdrawal in {atm['location']['city']} at "
                   f"{atm['booked_at'][11:16]}Z.")
        return summary, [
            (summary, [alert, _txn(posted, "booked_at", "merchant", "location")]),
            (f"{origin} to {destination} is about {_distance_km(origin, destination):,} km; "
             f"{minutes} minutes apart is impossible travel.",
             [_txn([home, abroad], "booked_at", "merchant.city", "merchant.country")]),
            ("The card has no travel notice on file.", [_src(TXNS, [acct], "card.travel_notice")]),
            ("This is card fraud, not money laundering: refer it to the fraud team and block the "
             "card.", [_src(TYPOLOGIES, [typology], "name", "next_step")])]
    if typology == "unexplained_round_amount_wires":
        if any(r["channel"] in ("wire_in", "wire_out") and r not in rows for r in postings):
            raise RuntimeError(f"{alert_id}: other wires on the account")
        summary = (f"{len(debits)} outbound wires of round amounts totalling {usd(total)} to "
                   f"one new payee between {first} and {last}.")
        return summary, [
            (summary, [alert, _txn(debits, "amount", "booked_at", "counterparty.name"),
                       everything]),
            ("No other wires on the account during the lookback.", [everything]),
            ("Purpose and source of funds are unknown: request information.",
             [_txn(debits, "description"), _src(TYPOLOGIES, [typology], "next_step")])]
    if typology == "funnel_account":
        wire = debits[-1]
        inflow = sum(r["amount"] for r in credits)
        senders = {r["counterparty"]["name"] for r in credits}
        hours = (_moment(wire) - _moment(credits[-1])).total_seconds() / 3600
        summary = (f"{len(credits)} inbound P2P transfers from {len(senders)} distinct senders "
                   f"totalling {usd(inflow)}, then an outbound wire of {usd(wire['amount'])} "
                   f"on {wire['booked_at'][:10]}.")
        return summary, [
            (summary, [alert, _txn(posted, "amount", "booked_at", "channel",
                                   "counterparty.name")]),
            (f"{wire['amount'] / inflow:.0%} of the P2P inflows left {hours:.0f} hours after the "
             "last credit.", [_txn(posted, "amount", "booked_at")]),
            ("Pattern fits a money-mule funnel account.",
             [_src(TYPOLOGIES, [typology], "description", "red_flags")])]
    if typology == "dormant_account_reactivation":
        inbound = credits[0]
        quiet_since = date.fromisoformat(account["history"]["last_customer_activity_on"])
        credited = date.fromisoformat(inbound["booked_at"][:10])
        dormant = _src(TXNS, [acct], "history.last_customer_activity_on",
                       "history.dormant_since")
        summary = (f"Dormant checking account received {usd(inbound['amount'])} from "
                   f"{inbound['counterparty']['name']} ({inbound['counterparty']['country']}) on "
                   f"{credited}, then {len(debits)} outbound wires totalling "
                   f"{usd(sum(r['amount'] for r in debits))} by {last}.")
        return summary, [
            (summary, [alert, _txn(posted, "amount", "booked_at", "counterparty.name",
                                   "counterparty.country"), dormant]),
            (f"No customer-initiated activity from {quiet_since} until the {credited} credit: "
             f"{_months_between(quiet_since, credited)} months.", [dormant, everything]),
            ("Source of the inbound funds is unexplained.",
             [_txn([inbound], "description", "counterparty.name")])]
    if typology == "third_party_cash_deposits":
        cities = sorted({r["location"]["city"] for r in posted})
        home = customer["home"]["city"]
        if home in cities:
            raise RuntimeError(f"{alert_id}: a third-party deposit was made in {home}")
        summary = (f"{len(posted)} cash deposits by third parties in {len(cities)} cities "
                   f"outside the home market between {first} and {last}, total {usd(total)}.")
        return summary, [
            (summary, [alert, _txn(posted, "amount", "booked_at", "location.city",
                                   "description"), _src(CUSTOMERS, [cid], "home.city")]),
            ("Depositors are not authorised signers.", [_txn(posted, "description")]),
            (f"The business is based in {home}, where none of the deposits was made.",
             [_src(CUSTOMERS, [cid], "home.city"), _txn(posted, "location.city")])]
    if typology == "elder_financial_exploitation":
        age = _age_on(customer["date_of_birth"], date(2026, 12, 1))
        amounts = [r["amount"] for r in debits]
        if amounts != sorted(amounts):
            raise RuntimeError(f"{alert_id}: the wire amounts do not escalate")
        summary = (f"{len(debits)} outbound wires totalling {usd(total)} to a new payee "
                   f"between {first} and {last}; customer is {age}.")
        return summary, [
            (summary, [alert, _txn(debits, "amount", "booked_at", "counterparty.name"),
                       _src(CUSTOMERS, [cid], "date_of_birth"), everything]),
            (f"Escalating amounts ({', '.join(usd(a) for a in amounts)}) to an investment club "
             f"payee ({debits[0]['counterparty']['name']}).",
             [_txn(debits, "amount", "counterparty.name")]),
            ("Contact the customer under the vulnerable-customer procedure.",
             [_src(TYPOLOGIES, [typology], "next_step")])]
    if typology == "explained_volume_spike":
        cutoff = HOLIDAY_SURGE_START.isoformat()
        surge = [r for r in posted if r["booked_at"][:10] >= cutoff]
        usual = [r for r in posted if r["booked_at"][:10] < cutoff]
        surge_avg = sum(r["amount"] for r in surge) / len(surge)
        usual_avg = sum(r["amount"] for r in usual) / len(usual)
        history = {m["month"]: m["total"] for m in account["history"]["card_settlements_by_month"]}
        months = _src(TXNS, [acct], "history.card_settlements_by_month")
        summary = (f"{len(surge)} card settlements from {surge[0]['booked_at'][:10]} to "
                   f"{surge[-1]['booked_at'][:10]} averaged {usd(surge_avg)}, "
                   f"{surge_avg / usual_avg:.1f} times the {usd(usual_avg)} average of the "
                   f"{len(usual)} earlier settlements since {D02_START}.")
        return summary, [
            (summary, [alert, _txn(posted, "amount", "booked_at")]),
            (f"Last year had the same peak: card settlements totalled "
             f"{usd(history['2025-10'])} in October 2025, {usd(history['2025-11'])} in "
             f"November and {usd(history['2025-12'])} in December, then "
             f"{usd(history['2026-01'])} in January 2026.", [months]),
            (f"Holiday-season peak consistent with the business type ({industry}).",
             [_src(CUSTOMERS, [cid], "industry"), months]),
            ("No change in counterparties or channels.",
             [_txn(posted, "channel", "description", "counterparty")])]
    if typology == "explained_large_inbound":
        inbound, transfer = credits[0], debits[0]
        summary = (f"Inbound wire of {usd(inbound['amount'])} on {first} described as sale "
                   f"proceeds, then {usd(transfer['amount'])} moved to a {WEALTH} account.")
        return summary, [
            (summary, [alert, _txn(posted, "amount", "booked_at", "description")]),
            ("Remitter is a title company and the description names the property.",
             [_txn([inbound], "counterparty.name", "description")]),
            (f"Funds stay inside {GROUP_NAME}.", [_txn([transfer], "channel", "description")])]
    if typology == "trade_based_money_laundering":
        october = [r for r in debits if r["booked_at"].startswith("2026-10")]
        november = [r for r in debits if r["booked_at"].startswith("2026-11")]
        october_avg = sum(r["amount"] for r in october) / len(october)
        november_avg = sum(r["amount"] for r in november) / len(november)
        goods = {r["description"].split(", ", 1)[1] for r in debits}
        if len(goods) != 1:
            raise RuntimeError(f"{alert_id}: the invoices describe different goods")
        supplier = debits[0]["counterparty"]
        summary = (f"November payments to {supplier['name']} ({supplier['country']}) averaged "
                   f"{usd(november_avg)}, {november_avg / october_avg:.1f} times the October "
                   f"average of {usd(october_avg)}.")
        return summary, [
            (summary, [alert, _txn(debits, "amount", "booked_at", "counterparty.name",
                                   "counterparty.country")]),
            (f"Every invoice describes the same goods ({goods.pop()}).",
             [_txn(debits, "description")]),
            ("Request invoices and shipping documents.",
             [_src(TYPOLOGIES, [typology], "next_step")])]
    raise ValueError(f"no alert text for typology {typology!r}")


def gen_aml_alerts(rng: random.Random, customers: list[dict], ledger: LedgerResult) -> list[dict]:
    """D03: 30 alerts with inline ``expected`` answer keys and a dev/held-out split.

    Facts come from every posting on the alert's account, not only the seeded ones, and
    generation stops if background activity would change a seeded pattern.
    """
    customer_by_id = {c["customer_id"]: c for c in customers}
    account_by_id = {a["account_id"]: a for a in ledger.accounts}
    postings: dict[str, list[dict]] = {}
    for row in ledger.transactions:
        postings.setdefault(row["account_id"], []).append(row)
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
    for index, (pattern_id, rule_id, disposition, typology, seeded, case_id) in enumerate(specs):
        alert_id = f"AML-2026-{5001 + index}"
        customer = customer_by_id[seeded[0]["customer_id"]]
        account = account_by_id[seeded[0]["account_id"]]
        on_account = postings[account["account_id"]]
        rows = _applicable(typology, on_account, seeded)
        if [r["transaction_id"] for r in rows] != [r["transaction_id"] for r in seeded]:
            raise RuntimeError(f"{alert_id}: other postings on {account['account_id']} change "
                               f"the seeded {typology} pattern")
        generated = datetime(2026, 12, 1 + (index // 12), 6, 0)
        hit = None
        if typology == "sanctions_lookalike":
            screened, country = novaliss["counterparty"]["name"], novaliss["counterparty"]["country"]
            hit = {"entry_id": entry[0], "list_name": WATCHLIST_NAME, "matched_name": entry[2],
                   "screened_name": screened,
                   "similarity": list_score(screened, entry)}
            listed = _src(WATCH, [entry[0]], "name", "aliases", "country")
            summary = (f"Retro screening matched beneficiary '{screened}' ({country}) to list "
                       f"entry {entry[0]} '{entry[2]}' ({entry[4]}) with similarity "
                       f"{hit['similarity']:.2f}.")
            facts = [
                (summary, [_src(ALERTS, [alert_id], "summary", "watchlist_hit"), listed,
                           _txn([novaliss], "counterparty.name", "counterparty.country")]),
                (f"Jurisdiction differs: {country} against {entry[4]}.",
                 [_txn([novaliss], "counterparty.country"), _src(WATCH, [entry[0]], "country")]),
                (f"No identifier links them: the entry is registered as {entry[6]}, and the "
                 "payment carries no registration number.",
                 [_src(WATCH, [entry[0]], "registration_number"), _txn([novaliss], "counterparty")]),
                ("Name similarity alone is not a match; the fan-out case stays open.",
                 [_src(TYPOLOGIES, [typology], "description"),
                  _src(ALERTS, [alert_id], "case.linked_alert_ids")])]
        else:
            summary, facts = _alert_facts(alert_id, typology, rows, customer, on_account, account)
        score = {"sar_recommended": (0.78, 0.97), "escalate_to_case": (0.6, 0.85),
                 "close_false_positive": (0.55, 0.75), "refer_to_fraud": (0.7, 0.9)}[disposition]
        alerts.append({
            "account_ids": [account["account_id"]],
            "alert_id": alert_id,
            "case": None if case_id is None else {
                "case_id": case_id, "opened_at": iso_utc(generated), "status": "open"},
            "customer_id": customer["customer_id"],
            "customer_name": customer["display_name"],
            "eval_split": "heldout" if index % 3 == 2 else "dev",
            "expected": {
                "approval_level": APPROVAL_LEVEL[disposition],
                "disposition": disposition,
                "fact_sources": [sources for _, sources in facts],
                "key_facts": [fact for fact, _ in facts],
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
# The usual next step for each typology: procedure, not the answer for a given alert.
NEXT_STEPS = {
    "structuring": "Open a case and recommend a SAR to the BSA officer when deposits are kept "
                   "under the CTR threshold.",
    "fan_out": "Open a case, review every beneficiary and recommend a SAR when the "
               "pass-through has no business reason.",
    "funnel_account": "Recommend a SAR when inflows from distinct senders leave almost at once.",
    "unexplained_round_amount_wires": "Open a case and request information on the purpose and "
                                      "source of funds.",
    "dormant_account_reactivation": "Open a case and ask the customer to explain the source of "
                                    "the funds.",
    "third_party_cash_deposits": "Open a case and identify the depositors and their link to "
                                 "the business.",
    "elder_financial_exploitation": "Open a case and contact the customer under the "
                                    "vulnerable-customer procedure.",
    "trade_based_money_laundering": "Open a case and request invoices and shipping documents.",
    "explained_volume_spike": "Close with a written rationale when history and the business "
                              "type explain the rise.",
    "explained_large_inbound": "Close with a written rationale when the source of the funds "
                               "is documented.",
    "large_cash_with_ctr": "Close with a written rationale when every deposit carries a CTR.",
    "payroll_fan_out": "Close with a written rationale when the payments are a regular payroll.",
    "sanctions_lookalike": "Close the screening hit with the identifiers that differ; keep any "
                           "related case open.",
    "geo_velocity": "Refer to the fraud team and block the card.",
}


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
        "typologies": [{"description": description, "name": name,
                        "next_step": NEXT_STEPS[typology], "red_flags": flags,
                        "regulatory_hooks": HOOKS.get(typology, ["BSA/AML"]), "rule": rule,
                        "typology": typology}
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
                    "expected_result": result, "list_name": WATCHLIST_NAME,
                    "matched_name": entries[entry_id][2],
                    "reference_similarity": list_score(subject, entries[entry_id]),
                    "subject": subject}
                   for check_id, context, subject, customer_id, entry_id, result, reasons in cases],
        "dataset": "D03",
        # Pinned in committed data; generate_data re-exports screening_similarity.
        "method": "screening_similarity() in src/fsi_workshop/generate_data.py",
        "synthetic": True,
        "threshold": SCREENING_THRESHOLD,
    }

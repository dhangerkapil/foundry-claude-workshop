"""A person who appears in several datasets keeps one identity.

D01 customer records, the pinned KYC file, the loan packets (D04) and the call
transcripts (D06) must agree on each person's date of birth and TIN (the full number
wherever two files show it in full), and birth dates must agree with any age a letter
states. An unkeyed mismatch would teach a reviewer to flag a problem the answer key does
not contain.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from fsi_workshop.data import data_dir

SYN = data_dir() / "synthetic"
INVALID_SSN = re.compile(r"9\d{2}-(0[1-9]|[1-4]\d)-\d{4}")
SEASONS = {"spring": (3, 4, 5, 6), "summer": (6, 7, 8, 9), "autumn": (9, 10, 11, 12),
           "winter": (12, 1, 2, 3)}


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def field(text: str, label: str) -> str:
    match = re.search(rf"^{label}: (.+)$", text, re.MULTILINE)
    assert match, label
    return match.group(1).strip()


def statements() -> list[tuple[str, dict[str, str]]]:
    rows = []
    for path in sorted((SYN / "loan_packets").rglob("04_personal_financial_statement_*.md")):
        text = path.read_text(encoding="utf-8")
        rows.append((path.parent.name, {"name": field(text, "Name"),
                                        "birth": field(text, "Date of birth"),
                                        "ssn": field(text, "Social Security number")}))
    return rows


def individuals() -> dict[str, dict]:
    return {c["display_name"]: c for c in jsonl(SYN / "meridian_customers.jsonl")
            if c["date_of_birth"]}


def test_loan_packets_reuse_the_identity_of_customers_and_their_kyc_file() -> None:
    people = individuals()
    kyc = {r["application_id"]: r for r in jsonl(SYN / "kyc_onboarding.jsonl")}
    seen: dict[str, tuple[str, str]] = {}
    shared = 0
    for packet, pfs in statements():
        identity = (pfs["birth"], pfs["ssn"])
        assert seen.setdefault(pfs["name"], identity) == identity, (packet, pfs["name"])
        assert INVALID_SSN.fullmatch(pfs["ssn"]), (packet, pfs["ssn"])
        person = people.get(pfs["name"])
        if person is None:
            continue
        shared += 1
        assert pfs["birth"] == person["date_of_birth"], (packet, pfs["name"])
        assert pfs["ssn"][-4:] == person["identifiers"]["tax_id_masked"][-4:], (packet, pfs["ssn"])
        files = [kyc[legacy]["narrative"] for legacy in person["legacy_ids"].values()
                 if legacy in kyc]
        assert files, f"{pfs['name']} has no pinned KYC file to compare with"
        for narrative in files:
            assert f"date of birth {pfs['birth']}" in narrative
            assert f"Taxpayer identification number on file is {pfs['ssn']}." in narrative
    assert shared, "no loan packet names a D01 customer; the cross-check proved nothing"


def test_packet_owners_match_the_borrower_record() -> None:
    customers = {c["customer_id"]: c for c in jsonl(SYN / "meridian_customers.jsonl")}
    for path in sorted((SYN / "loan_packets").glob("LP-*/application.json")):
        applicant = json.loads(path.read_text(encoding="utf-8"))["applicant"]
        customer = customers[applicant["customer_id"]]
        owners = {o["name"]: o["ownership_pct"] for o in applicant["owners"]}
        if customer["party_type"] == "individual":
            assert owners == {customer["display_name"]: 100}, path.parent.name
        else:
            assert owners == {p["name"]: p["ownership_pct"] for p in customer["related_parties"]
                              if p["ownership_pct"]}, path.parent.name


def test_birth_dates_agree_with_ages_stated_in_letters() -> None:
    births = {(packet, pfs["name"].split(" ")[0]): date.fromisoformat(pfs["birth"])
              for packet, pfs in statements()}
    checked = 0
    for letter in sorted((SYN / "loan_packets").glob("LP-*/09_applicant_letter.txt")):
        text = letter.read_text(encoding="utf-8")
        written = date.fromisoformat(field(text, "Date"))
        for first, age, season in re.findall(r"(\w+) turns (\d+) next (\w+)", text):
            born = births[(letter.parent.name, first)]
            birthday = born.replace(year=written.year + 1)
            assert birthday.year - born.year == int(age), (letter.parent.name, first)
            assert birthday.month in SEASONS[season], (letter.parent.name, first, born)
            checked += 1
    assert checked, "no letter states an age; the check proved nothing"


def test_callers_give_the_same_identity_on_every_call() -> None:
    customers = {c["customer_id"]: c for c in jsonl(SYN / "meridian_customers.jsonl")}
    seen: dict[str, tuple[str, str]] = {}
    for path in sorted((SYN / "contact_center_calls").glob("CALL-*.txt")):
        text = path.read_text(encoding="utf-8")
        answer = re.search(r"It's (\d{4}-\d{2}-\d{2}), and the last four are (\d{4})\.", text)
        if not answer:
            continue
        caller, identity = field(text, "caller"), answer.groups()
        assert seen.setdefault(caller, identity) == identity, (path.name, caller)
        customer = customers[field(text, "customer_id")]
        if customer["date_of_birth"]:
            assert identity == (customer["date_of_birth"],
                                customer["identifiers"]["tax_id_masked"][-4:]), path.name
    assert len(seen) > 1

"""D01: customers of the Meridian brands, including story anchors A1-A5."""

from __future__ import annotations

import random
from datetime import date
from typing import NotRequired, TypedDict

from fsi_workshop.datasets.common import (
    BANK,
    GROUP_NAME,
    INSURER,
    WEALTH,
    add_months,
    fake_ein,
    fake_iban_de,
    fake_lei,
    hamburg_phone,
    us_phone,
)

# ---------------------------------------------------------------------------
# D01. Customers and the anchor crosswalk (every Meridian notebook)
# ---------------------------------------------------------------------------

US_CITIES = {
    "Charlotte": ("NC", 704), "Jersey City": ("NJ", 201), "Des Moines": ("IA", 515),
    "Tempe": ("AZ", 480), "Columbus": ("OH", 614), "Providence": ("RI", 401),
    "Wilmington": ("DE", 302), "Fort Worth": ("TX", 817), "Boise": ("ID", 208),
    "Rochester": ("NY", 585), "Norfolk": ("VA", 757),
}
STREET_NAMES = ["Ferry Landing", "Quarry", "Juniper", "Lantern", "Beacon", "Millrace",
                "Orchard", "Granary", "Sexton", "Wharf"]
STREET_TYPES = ["Street", "Avenue", "Lane", "Road", "Way"]
RELATIONSHIP_MANAGERS = ["Lena Moreau", "Hugo Bergstrom", "Nadia Haddad", "Rafael Castellanos",
                         "Sofia Petrov"]
KYC_REVIEW_MONTHS = {"high": 12, "medium": 24, "low": 36}

PRODUCT_BRANDS = {
    "checking": BANK, "joint_checking": BANK, "savings": BANK, "credit_card": BANK,
    "auto_loan": BANK, "mortgage": BANK, "business_checking": BANK, "business_savings": BANK,
    "merchant_services": BANK, "commercial_card": BANK, "line_of_credit": BANK,
    "homeowners_policy": INSURER, "auto_policy": INSURER,
    "commercial_property_policy": INSURER, "cargo_policy": INSURER,
    "brokerage": WEALTH, "education_savings": WEALTH,
}

BG_FIRST_NAMES = ["Avery", "Briar", "Celeste", "Dorian", "Esme", "Florian", "Greer", "Hollis",
                  "Imogen", "Jasper", "Keziah", "Leopold", "Marisol", "Nico", "Oriel", "Pippa",
                  "Quentin", "Rhiannon", "Soren", "Thea", "Ulla", "Vaughn", "Wren", "Yara"]
BG_LAST_NAMES = ["Ashdown", "Brightwell", "Dunmore", "Fairbairn", "Hartigan", "Ivers", "Jessop",
                 "Kincaid", "Lockwood", "Marchetti", "Norland", "Oyelaran", "Pemberton",
                 "Rosales", "Stavrou", "Thorne", "Underhill", "Valcourt", "Yardley", "Zielinski"]
BUSINESS_PREFIXES = ["Lanternfield", "Fernhollow", "Stonecask", "Brackenridge", "Mossgate",
                     "Thistledown", "Larkmoor", "Pellbrook", "Ashcombe", "Quarrystone",
                     "Oakhaven", "Bramblecote", "Kettlewell", "Marrowind", "Glenmara"]
BUSINESS_KINDS = [
    ("Bakery", "Retail bakery", "llc"),
    ("Marine Supply", "Marine hardware retail", "llc"),
    ("Coffee Roasters", "Coffee roasting and wholesale", "llc"),
    ("Veterinary Clinic", "Veterinary services", "pllc"),
    ("Textiles", "Textile wholesale", "corporation"),
    ("Logistics", "Regional trucking", "llc"),
    ("Print Works", "Commercial printing", "corporation"),
    ("Physical Therapy", "Outpatient physical therapy", "pllc"),
    ("Auto Body", "Automotive repair", "llc"),
    ("Software", "Software development", "corporation"),
]
LEGAL_SUFFIX = {"llc": "LLC", "pllc": "PLLC", "corporation": "Inc."}


def _brands_for(products: list[str]) -> list[str]:
    used = {PRODUCT_BRANDS[p] for p in products}
    return [brand for brand in (BANK, INSURER, WEALTH) if brand in used]


def _party(name: str, role: str, ownership_pct: int | None = None) -> dict:
    return {"name": name, "ownership_pct": ownership_pct, "role": role}


def _customer(
    customer_id: str, display_name: str, party_type: str, legal_form: str, segment: str,
    city: str, region: str, country: str, email: str, phone: str, relationship_since: str,
    products: list[str], risk: str, last_review: str, *, anchor: str | None = None,
    industry: str | None = None, address_line: str = "", date_of_birth: str | None = None,
    tax_id: str | None = None, tax_id_masked: str | None = None, lei: str | None = None,
    external_iban: str | None = None, related_parties: list[dict] | None = None,
    kyc_status: str = "active", kyc_flags: list[str] | None = None,
    relationship_manager: str | None = None, legacy_ids: dict[str, str] | None = None,
) -> dict:
    review = date.fromisoformat(last_review)
    return {
        "anchor": anchor,
        "brands": _brands_for(products),
        "contact": {"email": email, "phone": phone},
        "customer_id": customer_id,
        "date_of_birth": date_of_birth,
        "display_name": display_name,
        "group": GROUP_NAME,
        "home": {"address_line": address_line, "city": city, "country": country,
                 "region": region},
        "identifiers": {"external_iban": external_iban, "lei": lei, "tax_id": tax_id,
                        "tax_id_masked": tax_id_masked},
        "industry": industry,
        "kyc": {
            "edd_required": risk == "high",
            "flags": sorted(kyc_flags or []),
            "last_review": last_review,
            "next_review_due": add_months(review, KYC_REVIEW_MONTHS[risk]).isoformat(),
            "risk_rating": risk,
            "status": kyc_status,
        },
        "legacy_ids": legacy_ids or {},
        "legal_form": legal_form,
        "party_type": party_type,
        "products": products,
        "related_parties": related_parties or [],
        "relationship_manager": relationship_manager,
        "relationship_since": relationship_since,
        "segment": segment,
        "synthetic": True,
    }


# Anchors A2 and A4 are pinned to rows that already exist (and keep their answer
# keys): complaint CMP-2026-9000 and KYC file KYC-2026-4001, both produced by the
# default seed. Names, e-mail, location and A4's TIN are copied from those rows (D01
# shows only its last four digits); phone numbers are re-issued in the fictional
# 555-01xx range. KYC-2026-4001 has two quirks the new datasets keep on purpose: the
# address "Des Moines, NJ" (Des Moines is in Iowa) and an expected monthly inbound volume
# far above A4's activity. The loan answer key and the crosswalk record both.
class _PinnedRow(TypedDict):
    dataset: str
    record_id: str
    full_name: str
    legacy_customer_id: str | None
    tin: NotRequired[str]
    expected_monthly_inbound: NotRequired[int]


PINNED_ROWS: dict[str, _PinnedRow] = {
    "A2": {"dataset": "complaints", "record_id": "CMP-2026-9000", "full_name": "Devin Okafor",
           "legacy_customer_id": "CUST-806884"},
    "A4": {"dataset": "kyc_onboarding", "record_id": "KYC-2026-4001",
           "full_name": "Mei Lindqvist", "legacy_customer_id": None, "tin": "986-44-7894",
           "expected_monthly_inbound": 60_000},
}


def _anchor_customers(rng: random.Random) -> list[dict]:
    return [
        _customer(
            "MFG-C-10001", "Tidewater Provisions LLC", "business", "llc", "small_business",
            "Norfolk", "VA", "US", "treasury@tidewater-provisions.invalid", us_phone(rng, 757),
            "2019-04-11", ["business_checking", "business_savings", "merchant_services",
                           "line_of_credit", "commercial_property_policy"],
            "medium", "2024-11-20", anchor="A1",
            industry="Wholesale grocery and food-service distribution",
            address_line="412 Ferry Landing Way", tax_id=fake_ein(rng),
            related_parties=[_party("Rosalind Avery", "managing_member", 60),
                             _party("Gideon Marsh", "member", 40)],
            kyc_flags=["cash_intensive_customers"], relationship_manager="Nadia Haddad",
        ),
        _customer(
            "MFG-C-10002", "Devin Okafor", "individual", "individual", "affluent",
            "Des Moines", "IA", "US", "devin.okafor@example.invalid", us_phone(rng, 515),
            "2024-05-17", ["checking", "credit_card", "auto_loan"], "low", "2024-05-17",
            anchor="A2", address_line="88 Orchard Avenue", date_of_birth="1988-09-14",
            tax_id_masked=f"***-**-{rng.randint(1000, 9999)}",
            legacy_ids={"complaints": "CUST-806884"},
        ),
        _customer(
            "MFG-C-10003", "Kestrel Freight GmbH", "business", "gmbh", "corporate",
            "Hamburg", "HH", "DE", "treasury@kestrel-freight.invalid", hamburg_phone(rng),
            "2021-09-06", ["business_checking", "cargo_policy"], "high", "2026-06-02",
            anchor="A3", industry="Freight forwarding and ocean logistics",
            address_line="Am Kesselhaken 9", lei=fake_lei(rng), external_iban=fake_iban_de(rng),
            related_parties=[_party("Annika Vossberg", "managing_director", 55),
                             _party("Jonas Elmhurst", "shareholder", 45)],
            kyc_flags=["cross_border_activity", "screening_lookalike_cleared"],
            relationship_manager="Hugo Bergstrom",
        ),
        _customer(
            "MFG-C-10004", "Mei Lindqvist", "individual", "sole_proprietorship",
            "small_business", "Des Moines", "NJ", "US", "mei.lindqvist@example.invalid",
            us_phone(rng, 201), "2026-07-14", ["business_checking"], "medium", "2026-07-14",
            anchor="A4", industry="Management consulting (trading as Lindqvist Advisory)",
            address_line="4341 Chestnut Lane", date_of_birth="1993-06-26",
            tax_id_masked=f"***-**-{PINNED_ROWS['A4']['tin'][-4:]}",
            kyc_status="pending_documents",
            kyc_flags=["sanctions_false_positive", "stale_proof_of_address"],
            relationship_manager="Lena Moreau", legacy_ids={"kyc_onboarding": "KYC-2026-4001"},
        ),
        _customer(
            "MFG-C-10005", "Harborview household", "household", "household", "affluent",
            "Providence", "RI", "US", "nora.harborview@example.invalid", us_phone(rng, 401),
            "2015-08-03", ["joint_checking", "homeowners_policy", "auto_policy",
                           "education_savings"], "low", "2024-08-03", anchor="A5",
            address_line="27 Wharf Road",
            related_parties=[_party("Nora Harborview", "primary_member"),
                             _party("Felix Harborview", "joint_member"),
                             _party("Ivy Harborview", "dependent")],
        ),
    ]


def _supporting_cast(rng: random.Random) -> list[dict]:
    """Named non-anchor customers that carry a typology, a decoy or a loan packet."""
    return [
        _customer(
            "MFG-C-10006", "Callum Reyes", "individual", "individual", "mass", "Columbus", "OH",
            "US", "callum.reyes@example.invalid", us_phone(rng, 614), "2018-02-26",
            ["checking", "savings"], "low", "2025-03-14", address_line="1530 Millrace Street",
            date_of_birth="1984-02-11", tax_id_masked=f"***-**-{rng.randint(1000, 9999)}",
        ),
        _customer(
            "MFG-C-10007", "Ines Achterberg", "individual", "individual", "affluent", "Rochester",
            "NY", "US", "ines.achterberg@example.invalid", us_phone(rng, 585), "2016-10-02",
            ["checking", "credit_card"], "low", "2024-10-02", address_line="9 Granary Lane",
            date_of_birth="1979-07-30", tax_id_masked=f"***-**-{rng.randint(1000, 9999)}",
        ),
        _customer(
            "MFG-C-10008", "Saltmarsh Bistro LLC", "business", "llc", "small_business",
            "Providence", "RI", "US", "owner@saltmarsh-bistro.invalid", us_phone(rng, 401),
            "2020-03-09", ["business_checking", "merchant_services"], "medium", "2025-09-30",
            industry="Full-service restaurant", address_line="61 Beacon Street",
            tax_id=fake_ein(rng), related_parties=[_party("Odette Quayle", "owner", 100)],
            kyc_flags=["cash_intensive_business"], relationship_manager="Sofia Petrov",
        ),
        _customer(
            "MFG-C-10009", "Copperleaf Dental Group PLLC", "business", "pllc", "small_business",
            "Charlotte", "NC", "US", "office@copperleaf-dental.invalid", us_phone(rng, 704),
            "2017-06-19", ["business_checking", "business_savings", "commercial_card"], "low",
            "2024-01-22", industry="Dental practice", address_line="300 Juniper Avenue",
            tax_id=fake_ein(rng),
            related_parties=[_party("Imara Ellery", "partner", 50),
                             _party("Linus Carrow", "partner", 50)],
            relationship_manager="Rafael Castellanos",
        ),
        _customer(
            "MFG-C-10010", "Ironbark Builders Inc.", "business", "corporation", "commercial",
            "Fort Worth", "TX", "US", "finance@ironbark-builders.invalid", us_phone(rng, 817),
            "2014-11-03", ["business_checking", "line_of_credit"], "medium", "2025-05-12",
            industry="Commercial construction", address_line="2200 Quarry Road",
            tax_id=fake_ein(rng),
            related_parties=[_party("Perrin Galloway", "president", 70),
                             _party("Tamsin Galloway", "secretary", 30)],
            relationship_manager="Rafael Castellanos",
        ),
        _customer(
            "MFG-C-10011", "Wrenford Analytics LLC", "business", "llc", "small_business",
            "Tempe", "AZ", "US", "hello@wrenford-analytics.invalid", us_phone(rng, 480),
            "2023-01-09", ["business_checking"], "low", "2025-12-01",
            industry="Data analytics consulting", address_line="77 Lantern Way",
            tax_id=fake_ein(rng), related_parties=[_party("Silas Whitlock", "owner", 100)],
            relationship_manager="Sofia Petrov",
        ),
    ]


def _background_customers(rng: random.Random, first_serial: int, count: int,
                          taken: set[str]) -> list[dict]:
    rows: list[dict] = []
    elderly_needed = 4
    for k in range(count):
        serial = first_serial + k
        city = rng.choice(sorted(US_CITIES))
        region, area = US_CITIES[city]
        address = (f"{rng.randint(10, 4999)} {rng.choice(STREET_NAMES)} "
                   f"{rng.choice(STREET_TYPES)}")
        since = date(rng.randint(2009, 2025), rng.randint(1, 12), rng.randint(1, 28))
        review = date(rng.randint(2024, 2026), rng.randint(1, 10), rng.randint(1, 28))
        risk = rng.choice(["low"] * 6 + ["medium"] * 3 + ["high"])
        kind = k % 10
        if kind < 6:
            while True:
                name = f"{rng.choice(BG_FIRST_NAMES)} {rng.choice(BG_LAST_NAMES)}"
                if name not in taken:
                    break
            taken.add(name)
            year = rng.randint(1938, 1949) if elderly_needed else rng.randint(1950, 2003)
            elderly_needed = max(0, elderly_needed - 1)
            products = ["checking"]
            products += [p for p, chance in (("savings", 0.25), ("credit_card", 0.35),
                                             ("auto_loan", 0.15), ("mortgage", 0.2),
                                             ("auto_policy", 0.25), ("brokerage", 0.15))
                         if rng.random() < chance]
            first, last = name.split(" ")
            rows.append(_customer(
                f"MFG-C-{serial}", name, "individual", "individual",
                rng.choice(["mass", "mass", "affluent", "private"]), city, region, "US",
                f"{first.lower()}.{last.lower()}@example.invalid", us_phone(rng, area),
                since.isoformat(), products, risk, review.isoformat(), address_line=address,
                date_of_birth=f"{year}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
                tax_id_masked=f"***-**-{rng.randint(1000, 9999)}",
            ))
        elif kind < 9:
            while True:
                word, (suffix, industry, form) = (rng.choice(BUSINESS_PREFIXES),
                                                  rng.choice(BUSINESS_KINDS))
                name = f"{word} {suffix} {LEGAL_SUFFIX[form]}"
                if name not in taken:
                    break
            taken.add(name)
            products = ["business_checking"]
            products += [p for p, chance in (("business_savings", 0.3),
                                             ("merchant_services", 0.5),
                                             ("commercial_card", 0.3), ("line_of_credit", 0.3),
                                             ("commercial_property_policy", 0.3))
                         if rng.random() < chance]
            slug = f"{word}-{suffix}".lower().replace(" ", "-")
            owner = f"{rng.choice(BG_FIRST_NAMES)} {rng.choice(BG_LAST_NAMES)}"
            rows.append(_customer(
                f"MFG-C-{serial}", name, "business", form,
                rng.choice(["small_business", "small_business", "commercial"]), city, region,
                "US", f"accounts@{slug}.invalid", us_phone(rng, area), since.isoformat(),
                products, risk, review.isoformat(), industry=industry, address_line=address,
                tax_id=fake_ein(rng), related_parties=[_party(owner, "owner", 100)],
                relationship_manager=rng.choice(RELATIONSHIP_MANAGERS),
            ))
        else:
            while True:
                last = rng.choice(BG_LAST_NAMES)
                name = f"{last} household"
                if name not in taken:
                    break
            taken.add(name)
            size = rng.randint(2, 3)
            firsts: list[str] = []
            while len(firsts) < size:
                candidate = rng.choice(BG_FIRST_NAMES)
                if candidate not in firsts:
                    firsts.append(candidate)
            members = [f"{first} {last}" for first in firsts]
            products = ["joint_checking", "homeowners_policy"]
            products += [p for p, chance in (("auto_policy", 0.7), ("education_savings", 0.4))
                         if rng.random() < chance]
            rows.append(_customer(
                f"MFG-C-{serial}", name, "household", "household",
                rng.choice(["mass", "affluent"]), city, region, "US",
                f"{members[0].split(' ')[0].lower()}.{last.lower()}@example.invalid",
                us_phone(rng, area), since.isoformat(), products, risk, review.isoformat(),
                address_line=address,
                related_parties=[_party(m, "primary_member" if i == 0 else "joint_member")
                                 for i, m in enumerate(members)],
            ))
    return rows


def gen_meridian_customers(rng: random.Random) -> list[dict]:
    """D01: 5 anchors, 6 named supporting customers and 49 background customers."""
    rows = _anchor_customers(rng) + _supporting_cast(rng)
    taken = {row["display_name"] for row in rows}
    rows += _background_customers(rng, 10012, 49, taken)
    return rows

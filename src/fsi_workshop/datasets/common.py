"""Shared building blocks for the Meridian datasets (D01-D08).

Seeds, brand names, formatting and business-day helpers, identifier helpers whose values
cannot belong to anyone, and the writers that serialise generated files.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta

# ===========================================================================
# Meridian story datasets D01-D08 (notebooks 37-62)
# ===========================================================================
#
# Five anchor customers (A1-A5) give every new dataset a shared key, so one story
# runs from onboarding to the examiner. Each dataset draws from its own
# ``random.Random`` seeded at ``seed + DATASET_SEED_OFFSETS[dataset_id]``. The four
# original datasets keep seeds ``seed`` to ``seed + 3`` and their draw order is
# untouched, which keeps their committed files byte-identical.
#
# Facts an answer key depends on (thresholds, typology amounts, policy rules) are
# constants or are computed from the generated rows. Random draws only fill in
# names, timestamps and background activity.
#
# Identifier safety. Every identifier is well-formed and none can belong to
# anyone: every full card number is a test number payment processors publish
# (4111 1111 1111 1111, 5555 5555 5555 4444); SSNs use area 9xx with group 01-49, which is
# neither a valid SSN nor a valid ITIN; EINs use prefix 00, which is never assigned; LEIs
# start with SYNT00; IBANs and ABA routing numbers pass their checksums but use bank
# codes no bank holds (a German bank code starting with 0, routing prefix 59, which is no
# Federal Reserve, thrift or electronic prefix); phone numbers use the ranges reserved for
# fiction (US 555-0100 to 555-0199, Hamburg 040 66969); e-mail domains end in .invalid;
# watch-list jurisdictions use the user-assigned ISO codes XA-XF.

DEFAULT_SEED = 20260101
DATASET_SEED_OFFSETS = {
    "D01": 101, "D02": 102, "D03": 103, "D04": 104,
    "D05": 105, "D06": 106, "D07": 107, "D08": 108,
}

GROUP_NAME = "Meridian Financial Group"
BANK = "Meridian Bank N.A."
INSURER = "Meridian Insurance Co."
WEALTH = "Meridian Wealth & Markets"
STAFF_DOMAIN = "meridianfg.invalid"


def dataset_rng(seed: int, dataset: str, part: int = 0) -> random.Random:
    """One generator per dataset (and per part), so datasets never share draws."""
    return random.Random(seed + DATASET_SEED_OFFSETS[dataset] + 1000 * part)  # noqa: S311 - deterministic synthetic fixture generation.


def iso_utc(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def usd(value: float) -> str:
    return f"${value:,.2f}"


def whole_usd(value: float) -> str:
    return f"${value:,.0f}"


# US federal holidays the Federal Reserve observes inside the story window.
BANK_HOLIDAYS = frozenset({
    date(2026, 10, 12), date(2026, 11, 11), date(2026, 11, 26), date(2026, 12, 25),
    date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15),
})


def is_business_day(day: date) -> bool:
    return day.weekday() < 5 and day not in BANK_HOLIDAYS


def add_business_days(start: date, days: int) -> date:
    current, added = start, 0
    while added < days:
        current += timedelta(days=1)
        if is_business_day(current):
            added += 1
    return current


def add_months(day: date, months: int) -> date:
    index = day.month - 1 + months
    return date(day.year + index // 12, index % 12 + 1, min(day.day, 28))


TEST_CARD_PREFIXES = {"visa": "411111111111", "mastercard": "555555555555"}
# Card numbers payment processors publish for testing (PayPal Developer, "Test Payflow
# transactions"), keyed by the first digit. Every full card number in the data is one of
# these, so it cannot be anyone's card.
PUBLISHED_TEST_PANS = {"4": "4111111111111111", "5": "5555555555554444", "3": "378282246310005"}


def fake_card(rng: random.Random, network: str = "visa") -> str:
    """The network's published test card number.

    A number in the network's test range is still drawn, so every later draw stays where it
    was. Accounts show cards masked; the card id, not the number, identifies a card.
    """
    return PUBLISHED_TEST_PANS[luhn_complete(TEST_CARD_PREFIXES[network], 16, rng)[0]]


def mask_pan(pan: str) -> str:
    return f"{pan[:6]}{'*' * (len(pan) - 10)}{pan[-4:]}"


def invalid_ssn(rng: random.Random) -> str:
    """Area 9xx with group 01-49: never a valid SSN, and outside every ITIN group range."""
    return f"9{rng.randint(0, 99):02d}-{rng.randint(1, 49):02d}-{rng.randint(1, 9999):04d}"


def fake_ein(rng: random.Random) -> str:
    """EIN prefix 00 is not assigned to any IRS campus."""
    return f"00-{rng.randint(0, 9_999_999):07d}"


def mod97(text: str) -> int:
    return int("".join(str(int(ch, 36)) for ch in text)) % 97


def fake_lei(rng: random.Random) -> str:
    """ISO 17442 shape with valid check digits, on the fictional prefix SYNT00."""
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    base = "SYNT00" + "".join(rng.choice(alphabet) for _ in range(12))
    return f"{base}{98 - mod97(base + '00'):02d}"


def fake_iban_de(rng: random.Random) -> str:
    """German IBAN with valid check digits; bank codes starting with 0 are not issued."""
    bban = f"0{rng.randint(0, 9_999_999):07d}{rng.randint(0, 9_999_999_999):010d}"
    return f"DE{98 - mod97(bban + 'DE00'):02d}{bban}"


def fake_routing(rng: random.Random) -> str:
    """ABA checksum-valid routing number with prefix 59, a range no bank is assigned."""
    body = "59" + "".join(str(rng.randint(0, 9)) for _ in range(6))
    total = sum(int(d) * w for d, w in zip(body, (3, 7, 1, 3, 7, 1, 3, 7), strict=True))
    return body + str((10 - total % 10) % 10)


def us_phone(rng: random.Random, area: int) -> str:
    return f"+1-{area}-555-01{rng.randint(0, 99):02d}"


def hamburg_phone(rng: random.Random) -> str:
    return f"+49-40-66969-{rng.randint(0, 999):03d}"


def masked_account(rng: random.Random) -> str:
    return f"acct ****{rng.randint(1000, 9999)}"


def luhn_complete(prefix: str, length: int, rng: random.Random) -> str:
    """Build a Luhn-valid number on a prefix. Only masked forms, last four digits or a
    published test number derived from it reach the data."""
    body = prefix + "".join(str(rng.randint(0, 9)) for _ in range(length - len(prefix) - 1))
    total = 0
    for i, ch in enumerate(reversed(body)):
        d = int(ch)
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return body + str((10 - total % 10) % 10)


def day_at(day: date, hour: int, minute: int) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute)


def cents(value: float) -> int:
    return round(value * 100)


@dataclass(frozen=True)
class Artifact:
    """One generated file; ``path`` is relative to the data directory, with / separators."""

    path: str
    content: str


@dataclass
class InventoryRow:
    dataset: str
    path: str
    count: int
    size: str
    purpose: str
    labs: str
    schemas: str


def to_jsonl(rows: list[dict]) -> str:
    return "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)


def to_json(value: object) -> str:
    return json.dumps(value, indent=2, sort_keys=True) + "\n"

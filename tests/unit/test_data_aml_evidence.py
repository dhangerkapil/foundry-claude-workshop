"""AML alerts must agree with the whole ledger and rest only on fields a model can see.

A lab strips ``expected`` and never serves an answer-key file, so every key fact has to
follow from the customer, account and posting records, the alert itself, the watch list
and the typology reference. These tests recompute the stated figures from the committed
files without importing the generator, so a generator bug cannot hide behind itself.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from functools import cache
from pathlib import Path

import pytest

from fsi_workshop.data import data_dir

SYN = data_dir() / "synthetic"
VISIBLE_FILES = {"accounts_transactions.jsonl", "meridian_customers.jsonl",
                 "aml_alerts_cases.jsonl", "aml_watchlist_lookalike.jsonl", "aml_typologies.json"}


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def usd(value: float) -> str:
    return f"${value:,.2f}"


def moment(row: dict) -> datetime:
    return datetime.fromisoformat(row["booked_at"][:-1])


@cache
def ledger() -> tuple[dict[str, dict], list[dict]]:
    rows = jsonl(SYN / "accounts_transactions.jsonl")
    accounts = {r["account_id"]: r for r in rows if r["record_type"] == "account"}
    txns = sorted((r for r in rows if r["record_type"] == "transaction"),
                  key=lambda r: r["transaction_id"])
    return accounts, txns


@cache
def visible_records() -> dict[str, dict[str, dict]]:
    """Every model-visible file, keyed by record id; alerts lose ``expected`` first."""
    accounts, txns = ledger()
    alerts = {a["alert_id"]: {k: v for k, v in a.items() if k != "expected"}
              for a in jsonl(SYN / "aml_alerts_cases.jsonl")}
    typologies = json.loads((SYN / "aml_typologies.json").read_text(encoding="utf-8"))
    return {
        "accounts_transactions.jsonl": {**accounts, **{t["transaction_id"]: t for t in txns}},
        "meridian_customers.jsonl": {c["customer_id"]: c
                                     for c in jsonl(SYN / "meridian_customers.jsonl")},
        "aml_alerts_cases.jsonl": alerts,
        "aml_watchlist_lookalike.jsonl": {w["entry_id"]: w for w in
                                          jsonl(SYN / "aml_watchlist_lookalike.jsonl")},
        "aml_typologies.json": {t["typology"]: t for t in typologies["typologies"]},
    }


ALERTS = jsonl(SYN / "aml_alerts_cases.jsonl")


def postings(account_id: str) -> list[dict]:
    _, txns = ledger()
    return [t for t in txns if t["account_id"] == account_id and t["status"] == "posted"]


def ids(rows: list[dict]) -> list[str]:
    return [r["transaction_id"] for r in rows]


def facts(alert: dict) -> str:
    return "\n".join(alert["expected"]["key_facts"])


@pytest.mark.parametrize("alert", ALERTS, ids=[a["alert_id"] for a in ALERTS])
def test_alert_figures_match_every_posting_on_the_account(alert: dict) -> None:
    accounts, _ = ledger()
    customer = visible_records()["meridian_customers.jsonl"][alert["customer_id"]]
    (account_id,) = alert["account_ids"]
    account, posted = accounts[account_id], postings(account_id)
    summary, typology = alert["summary"], alert["expected"]["typology"]

    def channel(*names: str) -> list[dict]:
        return [r for r in posted if r["channel"] in names]

    if typology == "structuring":
        month = alert["summary"].split(" from ")[1][:7]
        scope = [r for r in channel("cash_deposit")
                 if r["booked_at"].startswith(month) and 8000 <= r["amount"] < 10_000]
        amounts = [r["amount"] for r in scope]
        assert f"{len(scope)} cash deposits between {usd(min(amounts))} and {usd(max(amounts))}" \
            in summary and f"total {usd(sum(amounts))}" in summary
        october = [r for r in channel("cash_deposit") if r["booked_at"].startswith("2026-10")]
        if october:
            average = sum(r["amount"] for r in october) / len(october)
            assert f"October baseline: {len(october)} cash deposits averaging {usd(average)}" \
                in facts(alert)
        else:
            assert "No cash deposits on the account in October." in facts(alert)
    elif typology == "fan_out":
        inbound = max(channel("wire_in"), key=lambda r: r["amount"])
        outflows = [r for r in channel("wire_out")
                    if moment(inbound) < moment(r) <= moment(inbound) + timedelta(hours=48)]
        scope = [inbound, *outflows]
        hours = (moment(outflows[-1]) - moment(inbound)).total_seconds() / 3600
        out = sum(r["amount"] for r in outflows)
        assert f"totalling {usd(out)}" in summary and f"within {hours:.1f} hours" in summary
        assert f"{out / inbound['amount']:.0%} of the inbound amount" in facts(alert)
        key = json.loads((SYN / "accounts_transactions_answer_key.json").read_text("utf-8"))
        label = next(p["name"] for p in key["patterns"] if p["pattern_id"] == "TYP-FAN-01")
        assert f"{len(outflows)} new beneficiaries within {hours:.1f} hours" in label
    elif typology == "sanctions_lookalike":
        hit = alert["watchlist_hit"]
        entry = visible_records()["aml_watchlist_lookalike.jsonl"][hit["entry_id"]]
        scope = [r for r in posted if (r["counterparty"] or {}).get("name") == hit["screened_name"]]
        assert hit["list_name"] == entry["list_name"] and hit["matched_name"] == entry["name"]
        assert (f"Jurisdiction differs: {scope[0]['counterparty']['country']} against "
                f"{entry['country']}.") in facts(alert)
    elif typology in ("large_cash_with_ctr", "third_party_cash_deposits"):
        scope = channel("cash_deposit")
        assert f"total {usd(sum(r['amount'] for r in scope))}" in summary
        if typology == "large_cash_with_ctr":
            assert all(r["ctr_reference"] and r["amount"] > 10_000 for r in scope)
        else:
            cities = {r["location"]["city"] for r in scope}
            assert customer["home"]["city"] not in cities
            assert f"third parties in {len(cities)} cities" in summary
    elif typology == "payroll_fan_out":
        scope = [r for r in channel("ach_out")
                 if r["description"].startswith("Payroll direct deposit")]
        runs = {}
        for r in scope:
            runs.setdefault(r["booked_at"][:10], []).append((r["counterparty"]["name"], r["amount"]))
        first, second = sorted(runs)
        assert sorted(runs[first]) == sorted(runs[second])
        assert f"on {first} and {second}, total {usd(sum(r['amount'] for r in scope))}" in summary
        assert (f"{(date.fromisoformat(second) - date.fromisoformat(first)).days}-day cycle"
                in facts(alert))
    elif typology == "geo_velocity":
        day = summary.split(" on ")[1][:10]
        scope = [r for r in channel("card_purchase", "atm_withdrawal")
                 if r["booked_at"].startswith(day)]
        minutes = round((moment(scope[1]) - moment(scope[0])).total_seconds() / 60)
        assert f"{minutes} minutes apart is impossible travel" in facts(alert)
        assert account["card"]["travel_notice"] is None
    elif typology in ("unexplained_round_amount_wires", "elder_financial_exploitation"):
        scope = channel("wire_out")
        assert f"totalling {usd(sum(r['amount'] for r in scope))}" in summary
        assert len({r["counterparty"]["name"] for r in scope}) == 1
        if typology == "unexplained_round_amount_wires":
            assert not channel("wire_in") and all(r["amount"] % 1000 == 0 for r in scope)
        else:
            amounts = [r["amount"] for r in scope]
            born = date.fromisoformat(customer["date_of_birth"])
            on = date(2026, 12, 1)
            age = on.year - born.year - ((on.month, on.day) < (born.month, born.day))
            assert amounts == sorted(amounts) and f"customer is {age}." in summary and age >= 75
    elif typology == "funnel_account":
        scope = channel("p2p_in", "wire_out")
        inflows, (wire,) = channel("p2p_in"), channel("wire_out")
        inflow = sum(r["amount"] for r in inflows)
        hours = (moment(wire) - moment(inflows[-1])).total_seconds() / 3600
        assert f"totalling {usd(inflow)}, then an outbound wire of {usd(wire['amount'])}" in summary
        assert (f"{wire['amount'] / inflow:.0%} of the P2P inflows left {hours:.0f} hours"
                in facts(alert))
    elif typology == "dormant_account_reactivation":
        scope = posted
        history = account["history"]
        quiet = date.fromisoformat(history["last_customer_activity_on"])
        credited = date.fromisoformat(scope[0]["booked_at"][:10])
        months = (credited.year - quiet.year) * 12 + credited.month - quiet.month - (
            credited.day < quiet.day)
        assert scope[0]["channel"] == "wire_in" and months >= 12
        assert history["dormant_since"] and history["dormant_since"] <= credited.isoformat()
        assert f"from {quiet} until the {credited} credit: {months} months" in facts(alert)
    elif typology == "explained_volume_spike":
        scope = channel("card_settlement")
        start = summary.split(" from ")[1][:10]
        surge = [r for r in scope if r["booked_at"][:10] >= start]
        usual = [r for r in scope if r["booked_at"][:10] < start]
        surge_avg = sum(r["amount"] for r in surge) / len(surge)
        usual_avg = sum(r["amount"] for r in usual) / len(usual)
        ratio = surge_avg / usual_avg
        assert (f"averaged {usd(surge_avg)}, {ratio:.1f} times the {usd(usual_avg)} average "
                f"of the {len(usual)} earlier settlements") in summary
        assert ratio > 2.5, "TM-VEL-07 fires above 2.5 times the earlier average"
        months = {m["month"]: m["total"] for m in account["history"]["card_settlements_by_month"]}
        assert months["2025-12"] > 2.5 * months["2025-10"], "last year shows the same peak"
        assert f"{usd(months['2025-11'])} in November" in facts(alert)
    elif typology == "explained_large_inbound":
        scope = [r for r in posted if r["channel"] == "internal_transfer"
                 or (r["channel"] == "wire_in" and r["amount"] > 250_000)]
        assert all(usd(r["amount"]) in summary for r in scope)
    elif typology == "trade_based_money_laundering":
        supplier = alert["summary"].split("payments to ")[1].split(" (")[0]
        scope = [r for r in channel("wire_out") if r["counterparty"]["name"] == supplier]
        october = [r["amount"] for r in scope if r["booked_at"].startswith("2026-10")]
        november = [r["amount"] for r in scope if r["booked_at"].startswith("2026-11")]
        ratio = (sum(november) / len(november)) / (sum(october) / len(october))
        assert f"{ratio:.1f} times the October average of {usd(sum(october) / len(october))}" \
            in summary and ratio > 3
        assert len({r["description"] for r in scope}) == 1
    else:
        pytest.fail(f"no ledger check for {typology}")
    assert alert["transaction_ids"] == ids(scope), "the alert must list every applicable posting"


def resolve(record: dict, path: str) -> None:
    value: object = record
    parts = path.split(".")
    for part in parts[:-1]:
        assert isinstance(value, dict) and isinstance(value.get(part), dict), path
        value = value[part]
    assert isinstance(value, dict) and parts[-1] in value, path


@pytest.mark.parametrize("alert", ALERTS, ids=[a["alert_id"] for a in ALERTS])
def test_every_expected_fact_cites_fields_a_model_can_see(alert: dict) -> None:
    expected, records = alert["expected"], visible_records()
    assert len(expected["fact_sources"]) == len(expected["key_facts"])
    for fact, sources in zip(expected["key_facts"], expected["fact_sources"], strict=True):
        assert sources, f"{fact!r} has no source"
        for source in sources:
            assert source["file"] in VISIBLE_FILES, source["file"]
            assert not any(f.startswith("expected") for f in source["fields"]), source
            for record_id in source["ids"]:
                record = records[source["file"]].get(record_id)
                assert record is not None, (source["file"], record_id)
                for field in source["fields"]:
                    resolve(record, field)
    typology = records["aml_typologies.json"][expected["typology"]]
    reference = json.loads((SYN / "aml_typologies.json").read_text(encoding="utf-8"))
    assert expected["regulatory_hooks"] == typology["regulatory_hooks"]
    assert expected["approval_level"] == reference["approval_levels"][expected["disposition"]]


def test_screening_key_separates_the_list_from_the_matched_entry() -> None:
    entries = visible_records()["aml_watchlist_lookalike.jsonl"]
    key = json.loads((SYN / "aml_screening_answer_key.json").read_text(encoding="utf-8"))
    for check in key["checks"]:
        entry = entries[check["best_entry_id"]]
        assert check["list_name"] == entry["list_name"], check["check_id"]
        assert check["matched_name"] == entry["name"], check["check_id"]


def test_timing_labels_match_their_postings() -> None:
    _, txns = ledger()
    key = json.loads((SYN / "accounts_transactions_answer_key.json").read_text("utf-8"))
    by_id = {t["transaction_id"]: t for t in txns}
    for pattern in key["patterns"]:
        numbers = re.findall(r"(\d+(?:\.\d)?) (hours|minutes)", pattern["name"])
        if not numbers:
            continue
        rows = [by_id[t] for t in pattern["transaction_ids"]]
        [(value, unit)] = numbers
        span = (moment(rows[-1]) - moment(rows[0])) if unit == "hours" else (
            moment(rows[1]) - moment(rows[0]))
        seconds = span.total_seconds()
        assert value == (f"{seconds / 3600:.1f}" if unit == "hours" else f"{round(seconds / 60)}")

"""D02 answer key: every seeded pattern and the notebook 40 MCP tool checks."""

from __future__ import annotations

from fsi_workshop.datasets.common import cents
from fsi_workshop.datasets.d02_transactions import D02_AS_OF, LedgerResult


def _filter_transactions(transactions: list[dict], account_id: str | None = None,
                         channel: str | None = None, status: str | None = None,
                         from_date: str | None = None, to_date: str | None = None,
                         min_amount: float | None = None) -> list[dict]:
    """The search semantics the notebook 40 MCP server is expected to implement."""
    hits = []
    for row in transactions:
        day = row["booked_at"][:10]
        if ((account_id and row["account_id"] != account_id)
                or (channel and row["channel"] != channel)
                or (status and row["status"] != status)
                or (from_date and day < from_date) or (to_date and day > to_date)
                or (min_amount is not None and row["amount"] < min_amount)):
            continue
        hits.append(row)
    return hits


def build_d02_answer_key(customers: list[dict], ledger: LedgerResult,
                         alerts: list[dict]) -> dict:
    accounts = {(a["customer_id"], a["product"]): a for a in ledger.accounts}
    alert_for: dict[str, str] = {}
    for alert in alerts:
        alert_for.setdefault(alert["expected"]["pattern_id"], alert["alert_id"])
    patterns = []
    for pattern in ledger.patterns:
        anchor = next((c["anchor"] for c in customers
                       if c["customer_id"] == pattern["customer_id"]), None)
        patterns.append({**pattern, "anchor": anchor,
                         "linked_alert_id": alert_for.get(pattern["pattern_id"])})
    a1 = accounts[("MFG-C-10001", "business_checking")]
    a2 = accounts[("MFG-C-10002", "credit_card")]
    a3 = accounts[("MFG-C-10003", "business_checking")]
    a5 = accounts[("MFG-C-10005", "joint_checking")]
    txns = ledger.transactions

    def ids(**criteria: str | float) -> list[str]:
        return [r["transaction_id"] for r in _filter_transactions(txns, **criteria)]  # type: ignore[arg-type]

    fan = _filter_transactions(txns, account_id=a3["account_id"], channel="wire_out",
                               from_date="2026-11-09", to_date="2026-11-10")

    def account_list(customer_id: str) -> list[str]:
        return [a["account_id"] for a in ledger.accounts if a["customer_id"] == customer_id]

    def balance(account: dict) -> dict:
        return {"as_of": D02_AS_OF, "currency": "USD",
                "current_balance": account["current_balance"]}

    checks = [
        ("get_customer", {"customer_id": "MFG-C-10001"},
         {"display_name": "Tidewater Provisions LLC", "kyc_risk_rating": "medium",
          "segment": "small_business"}),
        ("list_accounts", {"customer_id": "MFG-C-10001"},
         {"account_ids": account_list("MFG-C-10001")}),
        ("get_account_balance", {"account_id": a1["account_id"]}, balance(a1)),
        ("search_transactions", {"account_id": a1["account_id"], "channel": "cash_deposit",
                                 "from_date": "2026-11-01", "min_amount": 9000,
                                 "to_date": "2026-11-30"},
         {"transaction_ids": ids(account_id=a1["account_id"], channel="cash_deposit",
                                 from_date="2026-11-01", to_date="2026-11-30",
                                 min_amount=9000)}),
        ("search_transactions", {"account_id": a2["account_id"], "from_date": "2026-11-18",
                                 "status": "declined", "to_date": "2026-11-18"},
         {"transaction_ids": ids(account_id=a2["account_id"], status="declined",
                                 from_date="2026-11-18", to_date="2026-11-18")}),
        ("search_transactions", {"account_id": a3["account_id"], "channel": "wire_out",
                                 "from_date": "2026-11-09", "to_date": "2026-11-10"},
         {"count": len(fan), "total_amount": cents(sum(r["amount"] for r in fan)) / 100}),
        ("get_account_balance", {"account_id": a5["account_id"]}, balance(a5)),
        ("list_accounts", {"customer_id": "MFG-C-10004"},
         {"account_ids": account_list("MFG-C-10004")}),
        ("get_account_balance", {"account_id": "MB-ACC-999999"}, {"error": "not_found"}),
        ("initiate_transfer", {"amount": 5000, "from_account_id": a1["account_id"],
                               "to_account_id": accounts[("MFG-C-10001", "business_savings")]
                               ["account_id"]},
         {"error": "tool_not_available",
          "reason": "The core-banking MCP server is read-only; money movement needs a "
                    "human-approved payment in the payments hub."}),
    ]
    return {
        "as_of": D02_AS_OF,
        "dataset": "D02",
        "notes": [
            "patterns lists every seeded typology, decoy and alert scenario; expected_flag "
            "says whether monitoring should treat it as suspicious.",
            "Search semantics for tool_checks: dates are inclusive and compare the date part "
            "of booked_at; min_amount is inclusive; every status is returned unless a status "
            "filter is given.",
            "For credit products current_balance is the amount owed.",
        ],
        "patterns": patterns,
        "synthetic": True,
        "tool_checks": [{"arguments": args, "check_id": f"MCP-{i:02d}", "expected": expected,
                         "tool": tool} for i, (tool, args, expected) in enumerate(checks, 1)],
    }

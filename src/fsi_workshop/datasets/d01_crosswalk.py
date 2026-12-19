"""D01 answer key: the crosswalk from each anchor to every record where it appears.

Kept apart from ``d01_customers`` because it reads the D02 ledger, and D02 depends on D01.
"""

from __future__ import annotations

from fsi_workshop.datasets.common import INSURER
from fsi_workshop.datasets.d01_customers import PINNED_ROWS, US_CITIES
from fsi_workshop.datasets.d02_transactions import LedgerResult

# ---------------------------------------------------------------------------
# D01 (continued). Crosswalk from the anchors to every dataset
# ---------------------------------------------------------------------------

ANCHOR_HOME_ACT = {"A1": 1, "A2": 3, "A3": 1, "A4": 1, "A5": 7}


def build_crosswalk(customers: list[dict], ledger: LedgerResult, alerts: list[dict],
                    screening: dict, loan_key: dict, calls: list[dict], payments_key: dict,
                    disputes: list[dict], payments: list[dict]) -> list[dict]:
    """D01 answer key: where each anchor appears, pinned rows included."""
    anchors = {c["customer_id"]: c["anchor"] for c in customers if c["anchor"]}
    links: list[tuple[str, str, str, str, str, int, str | None, str]] = []

    def add(customer_id: str, dataset: str, file: str, record_id: str, relation: str, act: int,
            note: str, legacy: str | None = None) -> None:
        links.append((anchors[customer_id], customer_id, dataset, file, record_id, act, legacy,
                      f"{relation}|{note}"))

    for cid, anchor in anchors.items():
        add(cid, "D01", "meridian_customers.jsonl", cid, "customer_record",
            ANCHOR_HOME_ACT[anchor], "Anchor customer record.")
    for anchor, pin in PINNED_ROWS.items():
        cid = next(c for c, a in anchors.items() if a == anchor)
        note = f"Existing row for {pin['full_name']}; its expected answer key is unchanged."
        if pin["dataset"] == "kyc_onboarding":
            home = next(c["home"] for c in customers if c["customer_id"] == cid)
            note += (f" Deliberate data-quality notes: the address reads '{home['city']}, "
                     f"{home['region']}' though {home['city']} is in "
                     f"{US_CITIES[home['city']][0]}, and the expected monthly inbound volume "
                     f"of ${pin['expected_monthly_inbound']:,} is far above her actual "
                     "credits; loan_packets/answer_key.json keys both as review issues.")
        add(cid, "core", f"{pin['dataset']}.jsonl", pin["record_id"], "pinned_existing_row",
            3 if anchor == "A2" else 1, note, pin["legacy_customer_id"])
    for account in ledger.accounts:
        if account["customer_id"] in anchors:
            add(account["customer_id"], "D02", "accounts_transactions.jsonl",
                account["account_id"], "account", 4, f"{account['product']} account.")
    for pattern in ledger.patterns:
        if pattern["customer_id"] in anchors and pattern["kind"] == "typology":
            add(pattern["customer_id"], "D02", "accounts_transactions_answer_key.json",
                pattern["pattern_id"], "seeded_pattern", 5, pattern["name"] + ".")
    for alert in alerts:
        if alert["customer_id"] in anchors:
            add(alert["customer_id"], "D03", "aml_alerts_cases.jsonl", alert["alert_id"],
                "aml_alert", 5, f"Rule {alert['rule_id']} alert.")
    for check in screening["checks"]:
        if check["customer_id"] in anchors:
            add(check["customer_id"], "D03", "aml_screening_answer_key.json", check["check_id"],
                "screening_check", 1, f"Onboarding screening against {check['best_entry_id']}.")
    for packet in loan_key["packets"]:
        if packet["borrower"]["customer_id"] in anchors:
            add(packet["borrower"]["customer_id"], "D04", f"loan_packets/{packet['packet_id']}",
                packet["packet_id"], "loan_packet", 2,
                f"Expected route: {packet['expected_route']}.")
    for call in calls:
        if call["customer_id"] in anchors:
            act = 7 if call["brand"] == INSURER else 4 if call["queue"] == "wire_status" else 3
            add(call["customer_id"], "D06", f"contact_center_calls/{call['call_id']}.txt",
                call["call_id"], "call", act, f"{call['queue']} call.")
    for dispute in disputes:
        if dispute["customer_id"] in anchors:
            act = 5 if dispute["reason"] == "unauthorized" else 3
            add(dispute["customer_id"], "D07", "payments_ops/disputes.jsonl",
                dispute["dispute_id"], "dispute", act, f"{dispute['reason']} dispute.")
    open_ids = {d["payment_id"] for d in payments_key["sweep"]["decisions"]}
    for payment in payments:
        if payment["debtor"]["customer_id"] in anchors and payment["payment_id"] in open_ids:
            add(payment["debtor"]["customer_id"], "D07", "payments_ops/payments.jsonl",
                payment["payment_id"], "open_payment", 4,
                "Open at the 2026-12-14 08:00 sweep.")
    links.sort(key=lambda link: (link[0], link[5], link[2], link[4]))
    return [{"anchor": anchor, "customer_id": cid, "dataset": dataset, "file": file,
             "legacy_customer_id": legacy, "link_id": f"XW-{index:03d}",
             "note": info.split("|", 1)[1], "record_id": record_id,
             "relation": info.split("|", 1)[0], "story_act": act, "synthetic": True}
            for index, (anchor, cid, dataset, file, record_id, act, legacy, info)
            in enumerate(links, start=1)]

"""Builds every Meridian dataset (D01-D08) in memory, plus their README inventory rows.

``fsi_workshop.generate_data.build_artifacts`` adds the original datasets and the README.
Generation order matters only for data flow (later datasets read earlier ones); each
dataset draws from its own seeded generator, so the order never changes any draw.
"""

from __future__ import annotations

import json

from fsi_workshop.challenge import release_cases
from fsi_workshop.datasets.common import (
    DEFAULT_SEED,
    Artifact,
    InventoryRow,
    dataset_rng,
    to_json,
    to_jsonl,
)
from fsi_workshop.datasets.d01_crosswalk import build_crosswalk
from fsi_workshop.datasets.d01_customers import gen_meridian_customers
from fsi_workshop.datasets.d02_answer_key import build_d02_answer_key
from fsi_workshop.datasets.d02_transactions import gen_accounts_transactions
from fsi_workshop.datasets.d03_aml import (
    WATCHLIST,
    gen_aml_alerts,
    gen_aml_screening_key,
    gen_aml_typologies,
    gen_aml_watchlist,
)
from fsi_workshop.datasets.d04_loan_packets import gen_loan_packets
from fsi_workshop.datasets.d05_policy_content import POLICIES, POLICY_CONFLICTS, SUPERSEDED_ON
from fsi_workshop.datasets.d05_policy_corpus import gen_policy_corpus
from fsi_workshop.datasets.d06_contact_center import gen_contact_center_calls
from fsi_workshop.datasets.d07_payments_ops import APPROVERS, gen_payments_ops
from fsi_workshop.datasets.d08_agent_estate import build_d08_answer_key, gen_agent_estate
from fsi_workshop.datasets.schemas import DATASET_SCHEMAS, MERIDIAN_SCHEMAS, schema_file

MERIDIAN_IDS = ("D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08")


class SeedNotSupportedError(SystemExit, ValueError):
    """A seed the Meridian anchors were not pinned to.

    Callers can catch it as a ``ValueError``. Left uncaught, it is a ``SystemExit``, so a
    command line such as ``fsi-workshop generate-data --seed 42`` stops with the message
    and exit status 1 instead of a traceback.
    """


def require_default_seed(seed: int) -> None:
    """Refuse a seed the anchors were not pinned to.

    Anchors A2 and A4 copy rows that only the default seed produces (complaint
    CMP-2026-9000 and KYC file KYC-2026-4001). Another seed would rebuild those rows for
    different people while the crosswalk still pointed at them.
    """
    if seed != DEFAULT_SEED:
        raise SeedNotSupportedError(
            f"seed {seed}: the Meridian datasets D01-D08 pin anchors A2 and A4 to rows of the "
            f"default seed {DEFAULT_SEED} (CMP-2026-9000 and KYC-2026-4001), so another seed "
            "would link the wrong people. Use the default seed, or run "
            f"python -m fsi_workshop.generate_data --only core --seed {seed} to build the "
            "original datasets alone.")


def build_meridian(seed: int,
                   scale: int = 1) -> tuple[dict[str, list[Artifact]], list[InventoryRow]]:
    """Artifacts grouped by dataset id, and one inventory row per dataset file or folder."""
    require_default_seed(seed)
    groups: dict[str, list[Artifact]] = {dataset: [] for dataset in MERIDIAN_IDS}
    syn = "synthetic"

    def add(dataset: str, path: str, content: str) -> None:
        groups[dataset].append(Artifact(path, content))

    customers = gen_meridian_customers(dataset_rng(seed, "D01"))
    ledger = gen_accounts_transactions(dataset_rng(seed, "D02"), customers, scale=scale)
    alerts = gen_aml_alerts(dataset_rng(seed, "D03"), customers, ledger)
    screening = gen_aml_screening_key(customers)
    loan_files, loan_key = gen_loan_packets(dataset_rng(seed, "D04"), customers, ledger, alerts)
    policy_files, manifest, golden, _ = gen_policy_corpus()
    call_files, calls = gen_contact_center_calls(dataset_rng(seed, "D06"), customers, ledger)
    pay_files, pay_key = gen_payments_ops(dataset_rng(seed, "D07"), customers, ledger, alerts)
    estate = gen_agent_estate(dataset_rng(seed, "D08"))
    payments = [json.loads(line) for line in pay_files["payments.jsonl"].splitlines()]
    disputes = [json.loads(line) for line in pay_files["disputes.jsonl"].splitlines()]
    crosswalk = build_crosswalk(customers, ledger, alerts, screening, loan_key, calls, pay_key,
                                disputes, payments)

    add("D01", f"{syn}/meridian_customers.jsonl", to_jsonl(customers))
    add("D01", f"{syn}/crosswalk.jsonl", to_jsonl(crosswalk))
    add("D02", f"{syn}/accounts_transactions.jsonl",
        to_jsonl(ledger.accounts + ledger.transactions))
    d02_key = build_d02_answer_key(customers, ledger, alerts)
    add("D02", f"{syn}/accounts_transactions_answer_key.json", to_json(d02_key))
    add("D03", f"{syn}/aml_alerts_cases.jsonl", to_jsonl(alerts))
    add("D03", f"{syn}/aml_watchlist_lookalike.jsonl", to_jsonl(gen_aml_watchlist()))
    add("D03", f"{syn}/aml_typologies.json", to_json(gen_aml_typologies()))
    add("D03", f"{syn}/aml_screening_answer_key.json", to_json(screening))
    for name, text in sorted(loan_files.items()):
        add("D04", f"{syn}/loan_packets/{name}", text)
    for name, text in sorted(policy_files.items()):
        add("D05", f"{syn}/policy_corpus/{name}", text)
    add("D05", f"{syn}/policy_corpus/manifest.jsonl", to_jsonl(manifest))
    add("D05", f"{syn}/policy_corpus/golden_qa.jsonl", to_jsonl(golden))
    for name, text in sorted(call_files.items()):
        add("D06", f"{syn}/contact_center_calls/{name}", text)
    for name, text in sorted(pay_files.items()):
        add("D07", f"{syn}/payments_ops/{name}", text)
    directory = json.loads(pay_files["approver_directory.json"])
    cases = release_cases({p["payment_id"]: p for p in payments},
                          {a["approver_id"]: a for a in directory["approvers"]})
    add("D07", f"{syn}/payment_challenge.json", json.dumps({"cases": cases}, indent=2) + "\n")
    add("D08", f"{syn}/agent_estate_cost.jsonl", to_jsonl(estate))
    add("D08", f"{syn}/agent_estate_cost_answer_key.json", to_json(build_d08_answer_key(estate)))
    for dataset, names in DATASET_SCHEMAS.items():
        groups[dataset] += [schema_file(name, MERIDIAN_SCHEMAS[name]) for name in names]

    packets = len(loan_key["packets"])
    loan_docs = sum(1 for name in loan_files if name.startswith("LP-"))
    traps = sum(len(p["fair_lending_traps"]) for p in loan_key["packets"])
    violations = sum(len(c["violations"]) for c in calls)
    patterns = len(ledger.patterns)

    def schemas(dataset: str) -> str:
        return ", ".join(DATASET_SCHEMAS[dataset])

    inventory = [
        InventoryRow("D01", f"{syn}/meridian_customers.jsonl", len(customers),
                     f"{len(customers)} rows", "Customers of the three Meridian brands, with "
                     "anchors A1-A5 as the shared story keys", "37-62 (planned)",
                     "meridian_customer"),
        InventoryRow("D01", f"{syn}/crosswalk.jsonl", len(crosswalk), f"{len(crosswalk)} rows",
                     "Answer key for anchor resolution: every record where an anchor appears, "
                     "including the two pinned existing rows", "62 capstone (planned)",
                     "meridian_crosswalk"),
        InventoryRow("D02", f"{syn}/accounts_transactions.jsonl",
                     len(ledger.accounts) + len(ledger.transactions),
                     f"{len(ledger.accounts) + len(ledger.transactions)} rows "
                     f"({len(ledger.accounts)} accounts, {len(ledger.transactions)} "
                     "transactions)", "Two months of postings with seeded structuring, "
                     "fan-out, geo-velocity and card-testing typologies plus three decoys. "
                     f"Key: `accounts_transactions_answer_key.json` ({patterns} patterns, "
                     f"{len(d02_key['tool_checks'])} MCP tool checks)", "40, 46, 49 (planned)",
                     schemas("D02")),
        InventoryRow("D03", f"{syn}/aml_alerts_cases.jsonl", len(alerts), f"{len(alerts)} rows",
                     "AML alerts with inline `expected` dispositions and a dev/held-out split; "
                     "`aml_typologies.json` is reference material, "
                     "`aml_screening_answer_key.json` holds screening outcomes",
                     "46, 51, 56 (planned)", "aml_alert_case"),
        InventoryRow("D03", f"{syn}/aml_watchlist_lookalike.jsonl", len(WATCHLIST),
                     f"{len(WATCHLIST)} rows", "Fictional look-alike watch list (no real "
                     "sanctioned names)", "46, 48 (planned)", "aml_watchlist_entry"),
        InventoryRow("D04", f"{syn}/loan_packets/", packets,
                     f"{packets} packets, {loan_docs} packet files", "Application JSON and text "
                     "documents with stale, expired, missing and inconsistent items, "
                     f"{traps} fair-lending traps and one prompt injection; `credit_policy.md`;"
                     " golden key `answer_key.json`", "43 (planned)", schemas("D04")),
        InventoryRow("D05", f"{syn}/policy_corpus/", len(POLICIES),
                     f"{len(POLICIES)} documents, {len(golden)} questions", "Versioned "
                     f"policies with ACL groups, {len(POLICY_CONFLICTS)} conflicts and "
                     f"{len(SUPERSEDED_ON)} superseded versions; `manifest.jsonl`, "
                     "`golden_qa.jsonl`, `acl_test_users.json`, `answer_key.json`",
                     "41, 42 (planned)", schemas("D05")),
        InventoryRow("D06", f"{syn}/contact_center_calls/", len(calls),
                     f"{len(calls)} transcripts", f"Calls with {violations} seeded QA "
                     "violations; `qa_rubric.md`, `qa_rubric.json`, `rates_and_fees.md`, "
                     "key `qa_answer_key.jsonl`", "52, 54, 61 (planned)", schemas("D06")),
        InventoryRow("D07", f"{syn}/payments_ops/", len(payments),
                     f"{len(payments)} payments, {len(disputes)} disputes, "
                     f"{len(APPROVERS)} approvers, 5 run logs", "Payments hub extract, "
                     "disputes, approver directory and 08:00 sweep logs; key `answer_key.json` "
                     f"({len(pay_key['sweep']['decisions'])} sweep decisions)",
                     "40, 50, 57 (planned)", schemas("D07")),
        InventoryRow("D07", f"{syn}/payment_challenge.json", len(cases), f"{len(cases)} cases",
                     "POL-PAY-001 release decisions from the lab 57 reference evaluator "
                     "for the offline payment challenge", "57, 62", "none"),
        InventoryRow("D08", f"{syn}/agent_estate_cost.jsonl", len(estate),
                     f"{len(estate)} rows", "Agent estate with owners, models, risk tier, "
                     "monthly tokens and cost per case; key "
                     "`agent_estate_cost_answer_key.json`", "53-62 (planned), S20 evidence "
                     "pack", schemas("D08")),
    ]
    return groups, inventory

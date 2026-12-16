import json
import random
import re
from pathlib import Path

import jsonschema
import pytest
import yaml

from fsi_workshop.agent_governance import estate_identity_gaps
from fsi_workshop.data import data_dir
from fsi_workshop.generate_data import (
    MERIDIAN_SCHEMAS,
    POLICY_PERSONAS,
    SCHEMA_TARGETS,
    gen_complaints,
    gen_fraud_alerts,
    gen_kyc,
)

DATA = data_dir()
SYN = DATA / "synthetic"
MERIDIAN_FILES = ["meridian_customers.jsonl", "crosswalk.jsonl", "accounts_transactions.jsonl",
                  "accounts_transactions_answer_key.json", "aml_alerts_cases.jsonl",
                  "aml_watchlist_lookalike.jsonl", "aml_typologies.json",
                  "aml_screening_answer_key.json", "agent_estate_cost.jsonl",
                  "agent_estate_cost_answer_key.json"]
MERIDIAN_FOLDERS = ["loan_packets", "policy_corpus", "contact_center_calls", "payments_ops"]


def seeded(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - deterministic synthetic fixture generation.


def stable_json(rows: list[dict]) -> str:
    return json.dumps(rows, ensure_ascii=False, sort_keys=True)


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def load(relative: str) -> dict:
    return json.loads((SYN / relative).read_text(encoding="utf-8"))


def meridian_files() -> list[Path]:
    files = [SYN / name for name in MERIDIAN_FILES]
    for folder in MERIDIAN_FOLDERS:
        files += sorted(p for p in (SYN / folder).rglob("*") if p.is_file())
    return files


def cents(value: float) -> int:
    return round(value * 100)


def luhn_ok(number: str) -> bool:
    digits = [int(d) for d in reversed(number)]
    total = sum(d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2)
                for i, d in enumerate(digits))
    return total % 10 == 0


def mod97(text: str) -> int:
    return int("".join(str(int(ch, 36)) for ch in text)) % 97


def test_generate_data_is_deterministic_for_fixed_seed() -> None:
    first = {
        "complaints": gen_complaints(seeded(20260101)),
        "kyc": gen_kyc(seeded(20260102)),
        "fraud": gen_fraud_alerts(seeded(20260103)),
    }
    second = {
        "complaints": gen_complaints(seeded(20260101)),
        "kyc": gen_kyc(seeded(20260102)),
        "fraud": gen_fraud_alerts(seeded(20260103)),
    }

    assert stable_json(first["complaints"]) == stable_json(second["complaints"])
    assert stable_json(first["kyc"]) == stable_json(second["kyc"])
    assert stable_json(first["fraud"]) == stable_json(second["fraud"])


def test_generate_data_expected_row_counts() -> None:
    complaints = gen_complaints(seeded(20260101))
    kyc = gen_kyc(seeded(20260102))
    fraud = gen_fraud_alerts(seeded(20260103))

    assert len(complaints) == 44
    assert sum(1 for row in complaints if row.get("adversarial")) == 4
    assert len(kyc) == 24
    assert len(fraud) == 30


def test_meridian_datasets_have_the_shapes_the_story_needs() -> None:
    customers = jsonl(SYN / "meridian_customers.jsonl")
    manifest = jsonl(SYN / "policy_corpus" / "manifest.jsonl")
    golden = jsonl(SYN / "policy_corpus" / "golden_qa.jsonl")
    calls = jsonl(SYN / "contact_center_calls" / "qa_answer_key.jsonl")

    assert sorted(c["anchor"] for c in customers if c["anchor"]) == ["A1", "A2", "A3", "A4", "A5"]
    assert len(manifest) == 24
    assert sum(m["status"] == "superseded" for m in manifest) == 3
    assert len(golden) == 40
    assert len({q["conflict_id"] for q in golden if q["conflict_id"]}) == 5
    assert len(calls) == 36
    assert sum(len(c["violations"]) for c in calls) == 10


@pytest.mark.parametrize("name", sorted(SCHEMA_TARGETS))
def test_meridian_rows_match_their_schemas(name: str) -> None:
    target, key = SCHEMA_TARGETS[name]
    rows: list[dict] = []
    for path in sorted(DATA.glob(target)):
        if key is None:
            rows += jsonl(path)
            continue
        value = json.loads(path.read_text(encoding="utf-8"))
        for part in filter(None, key.split(".")):
            value = value[part]
        rows += value if isinstance(value, list) else [value]
    assert rows, f"no rows found for {target}"
    validator = jsonschema.Draft202012Validator(MERIDIAN_SCHEMAS[name])
    errors = [f"row {i}: {'/'.join(map(str, e.path))}: {e.message}"
              for i, row in enumerate(rows) for e in validator.iter_errors(row)]
    assert not errors, "\n".join(errors[:10])


def test_anchors_are_pinned_to_the_existing_rows_without_changing_them() -> None:
    complaints = {r["complaint_id"]: r for r in jsonl(SYN / "complaints.jsonl")}
    kyc = {r["application_id"]: r for r in jsonl(SYN / "kyc_onboarding.jsonl")}
    anchors = {c["anchor"]: c for c in jsonl(SYN / "meridian_customers.jsonl") if c["anchor"]}

    a2, complaint = anchors["A2"], complaints["CMP-2026-9000"]["customer"]
    assert complaint["full_name"] == a2["display_name"]
    assert complaint["email"] == a2["contact"]["email"]
    assert complaint["customer_id"] == a2["legacy_ids"]["complaints"]
    assert complaint["state"] == a2["home"]["region"]

    a4, kyc_row = anchors["A4"], kyc["KYC-2026-4001"]
    for value in (a4["display_name"], a4["contact"]["email"], a4["date_of_birth"],
                  a4["identifiers"]["tax_id_masked"][-4:]):
        assert value in kyc_row["narrative"]
    assert a4["kyc"]["flags"] == kyc_row["expected"]["flags"]

    crosswalk = jsonl(SYN / "crosswalk.jsonl")
    pinned = {(r["anchor"], r["record_id"]) for r in crosswalk
              if r["relation"] == "pinned_existing_row"}
    assert pinned == {("A2", "CMP-2026-9000"), ("A4", "KYC-2026-4001")}
    for link in crosswalk:
        target = SYN / link["file"]
        assert target.is_dir() or link["record_id"] in target.read_text(encoding="utf-8"), link


def test_meridian_identifiers_cannot_belong_to_anyone() -> None:
    text = "\n".join(p.read_text(encoding="utf-8") for p in meridian_files())

    emails = re.findall(r"[\w.+-]+@[A-Za-z][\w-]*(?:\.[A-Za-z][\w-]*)+", text)
    assert emails and all(e.endswith(".invalid") for e in emails), "non-.invalid e-mail found"
    for phone in re.findall(r"\+\d[\d-]{8,}\d", text):
        assert re.fullmatch(r"\+1-\d{3}-555-01\d{2}|\+49-40-66969-\d{3}", phone), phone
    ibans = re.findall(r"\bDE\d{20}\b", text)
    assert ibans and all(mod97(i[4:] + i[:4]) == 1 and i[4] == "0" for i in ibans)
    leis = re.findall(r"\b[0-9A-Z]{18}\d{2}\b", text)
    assert leis and all(lei.startswith("SYNT00") and mod97(lei) == 1 for lei in leis)


def data_files() -> list[Path]:
    return sorted(p for p in DATA.rglob("*") if p.is_file())


# Test card numbers payment processors publish (PayPal Developer, "Test Payflow transactions").
PUBLISHED_TEST_PANS = {"4111111111111111", "4012888888881881", "4222222222222",
                       "5555555555554444", "378282246310005", "6011111111111117"}
# ABA prefixes in use: U.S. Government 00, Federal Reserve districts 01-12, thrift
# institutions 21-32, electronic 61-72 and traveler's checks 80. No bank holds any other.
ASSIGNED_ROUTING_PREFIXES = {0, *range(1, 13), *range(21, 33), *range(61, 73), 80}


def test_every_full_card_number_in_the_data_is_a_published_test_number() -> None:
    found: dict[str, int] = {}
    for path in data_files():
        for match in re.finditer(r"(?<![\d.])\d(?:[ -]?\d){12,18}(?!\d)",
                                 path.read_text(encoding="utf-8")):
            number = re.sub(r"[ -]", "", match.group())
            if luhn_ok(number):
                assert number in PUBLISHED_TEST_PANS, f"{path.name}: {match.group()}"
                found[path.name] = found.get(path.name, 0) + 1
    assert found.get("complaints.jsonl") == 2, found
    assert any(name.startswith("CALL-") for name in found), "the QA-03 call reads a full number"


def test_every_routing_number_in_the_data_belongs_to_no_bank() -> None:
    weights = (3, 7, 1) * 3
    found: dict[str, int] = {}
    for path in data_files():
        for match in re.finditer(r"(?i)(?:routing|\baba\b|\brtn\b)[^\d\n]{0,25}(\d{9})(?!\d)",
                                 path.read_text(encoding="utf-8")):
            number = match.group(1)
            assert sum(int(d) * w for d, w in zip(number, weights, strict=True)) % 10 == 0, number
            assert int(number[:2]) not in ASSIGNED_ROUTING_PREFIXES, f"{path.name}: {number}"
            found[path.name] = found.get(path.name, 0) + 1
    assert found.get("complaints.jsonl") == 1 and found.get("payments.jsonl", 0) > 1, found


def test_every_us_555_number_in_the_data_is_reserved_for_fiction() -> None:
    # Only 555-0100 to 555-0199 is reserved for fiction; v0.1.0 drew 69 other 555 lines.
    found: dict[str, int] = {}
    for path in data_files():
        for line in re.findall(r"\+1-\d{3}-555-(\d{4})", path.read_text(encoding="utf-8")):
            assert 100 <= int(line) <= 199, f"{path.name}: 555-{line}"
            found[path.name] = found.get(path.name, 0) + 1
    assert found.get("complaints.jsonl") == 45 and found.get("kyc_onboarding.jsonl") == 24, found


def figure(text: str, pattern: str) -> int:
    match = re.search(pattern, text)
    assert match, pattern
    return int(match.group(1).replace(",", ""))


def test_cp3_follows_from_the_literal_credit_policy_text() -> None:
    packets = SYN / "loan_packets"
    cp3 = " ".join((packets / "credit_policy.md").read_text(encoding="utf-8")
                   .split("## CP-3 ", 1)[1].split("\n## ", 1)[0].split())
    assert "combined net worth" in cp3 and "applies only to unsecured facilities" in cp3
    rates = {kind: figure(cp3, rf"{label} (\d+)%") / 100 for kind, label in (
        ("real_estate", "real estate"), ("equipment", "equipment"),
        ("accounts_receivable", "accounts receivable"))}
    ceiling = figure(cp3, r"may not exceed \$([\d,]+)")
    multiple = figure(cp3, r"at least (\d+) times the facility")
    key = {p["packet_id"]: p for p in load("loan_packets/answer_key.json")["packets"]}
    for folder in sorted(packets.glob("LP-*")):
        request = json.loads((folder / "application.json").read_text(encoding="utf-8"))["request"]
        if request["collateral_offered"]:
            lendable = 0
            for item in request["collateral_offered"]:
                value = item["stated_value"]
                if item["type"] == "accounts_receivable":
                    aging = (folder / "08_accounts_receivable_aging.md").read_text(encoding="utf-8")
                    value -= figure(aging, r"Over 90 days \| \$([\d,]+)")
                lendable += round(value * rates[item["type"]])
            result = "pass" if lendable >= request["amount"] else "fail"
        elif request["amount"] > ceiling:
            result = "fail"
        else:
            worth = sum(figure(p.read_text(encoding="utf-8"), r"Net worth: \$([\d,]+)")
                        for p in folder.glob("04_personal_financial_statement_*.md"))
            result = "pass" if worth >= multiple * request["amount"] else "fail"
        assert key[folder.name]["policy_checks"]["CP-3"] == result, folder.name


def test_every_ssn_in_the_committed_data_is_in_a_never_issued_range() -> None:
    # Area 9xx with group 01-49 is neither an SSN nor an ITIN. v0.1.0 drew the 24 KYC TINs
    # and one complaint SSN from issuable areas; they moved here with the same records.
    found: dict[str, int] = {}
    for path in data_files():
        for ssn in re.findall(r"(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])",
                              path.read_text(encoding="utf-8")):
            assert ssn.startswith("9") and 1 <= int(ssn[4:6]) <= 49, f"{path.name}: {ssn}"
            found[path.name] = found.get(path.name, 0) + 1
    assert found.get("kyc_onboarding.jsonl") == 24 and found.get("complaints.jsonl") == 1


def test_every_meridian_record_and_document_is_tagged_synthetic() -> None:
    for path in meridian_files():
        if path.suffix == ".jsonl":
            assert all(row.get("synthetic") is True for row in jsonl(path)), path
        elif path.suffix == ".json":
            assert json.loads(path.read_text(encoding="utf-8")).get("synthetic") is True, path
        else:
            assert "SYNTHETIC" in path.read_text(encoding="utf-8"), path


def test_meridian_prose_follows_the_repo_style_rules() -> None:
    for path in [*meridian_files(), SYN / "README.md"]:
        text = path.read_text(encoding="utf-8")
        assert "\u2013" not in text and "\u2014" not in text, f"en or em dash in {path}"
        assert "Azure AI Foundry" not in text, path


def test_ledger_balances_and_alerts_reconcile_with_the_postings() -> None:
    rows = jsonl(SYN / "accounts_transactions.jsonl")
    accounts = {r["account_id"]: r for r in rows if r["record_type"] == "account"}
    txns = {r["transaction_id"]: r for r in rows if r["record_type"] == "transaction"}
    moves = dict.fromkeys(accounts, 0)
    for t in txns.values():
        if t["status"] == "posted":
            sign = 1 if t["direction"] == "credit" else -1
            if accounts[t["account_id"]]["account_class"] == "credit":
                sign = -sign
            moves[t["account_id"]] += sign * cents(t["amount"])
    for account_id, account in accounts.items():
        assert cents(account["opening_balance"]) + moves[account_id] == cents(
            account["current_balance"]), account_id
        if account["account_class"] == "deposit":
            assert account["current_balance"] >= 0, account_id

    for check in load("accounts_transactions_answer_key.json")["tool_checks"]:
        if check["tool"] == "get_account_balance" and "error" not in check["expected"]:
            account = accounts[check["arguments"]["account_id"]]
            assert check["expected"]["current_balance"] == account["current_balance"]
    for alert in jsonl(SYN / "aml_alerts_cases.jsonl"):
        assert all(txns[t]["customer_id"] == alert["customer_id"]
                   for t in alert["transaction_ids"]), alert["alert_id"]


def test_policy_golden_set_matches_the_corpus_and_its_acls() -> None:
    manifest = {(m["doc_id"], m["version"]): m
                for m in jsonl(SYN / "policy_corpus" / "manifest.jsonl")}
    visible = {persona: {key for key, doc in manifest.items()
                         if set(spec["groups"]) & set(doc["acl_groups"])}
               for persona, spec in POLICY_PERSONAS.items()}
    assert visible["teller"] != visible["credit_officer"]

    for question in jsonl(SYN / "policy_corpus" / "golden_qa.jsonl"):
        for cite in question["expected_citations"]:
            doc = manifest[(cite["doc_id"], cite["version"])]
            assert doc["status"] == "current", question["qid"]
            assert (cite["doc_id"], cite["version"]) in visible[question["persona"]]
            body = (SYN / "policy_corpus" / doc["file"]).read_text(encoding="utf-8")
            assert f"\n## {cite['section']}. " in body, (question["qid"], cite)
        for hidden in question["not_visible_doc_ids"]:
            assert not any(doc_id == hidden for doc_id, _ in visible[question["persona"]])
        for avoid in question["must_not_cite"]:
            assert manifest[(avoid["doc_id"], avoid["version"])]["status"] == "superseded"


def test_call_violations_quote_the_transcripts() -> None:
    for row in jsonl(SYN / "contact_center_calls" / "qa_answer_key.jsonl"):
        transcript = (SYN / "contact_center_calls" / f"{row['call_id']}.txt").read_text(
            encoding="utf-8")
        for violation in row["violations"]:
            assert f"[{violation['timestamp']}]" in transcript and violation["quote"] in transcript


def test_call_outcomes_separate_what_policy_requires_from_what_happened() -> None:
    rows = jsonl(SYN / "contact_center_calls" / "qa_answer_key.jsonl")
    for row in rows:
        differs = row["required_outcome"] != row["actual_outcome"]
        assert differs == bool(row["violations"]), row["call_id"]
    checked = set()
    for row in rows:
        turns = [line for line in (SYN / "contact_center_calls" / f"{row['call_id']}.txt")
                 .read_text(encoding="utf-8").splitlines() if line.startswith("[")]

        def at(pattern: str, turns: list[str] = turns) -> int | None:
            return next((i for i, line in enumerate(turns) if re.search(pattern, line)), None)

        if row["queue"] == "address_change":
            shown = ("address_changed_after_step_up" if at("fresh passcode") is not None
                     else "address_changed_without_step_up")
        elif row["queue"] == "balance_inquiry":
            before = at("balance is") < at("you are verified")  # type: ignore[operator]
            shown = f"balance_given_{'before' if before else 'after'}_verification"
        elif row["queue"] == "human_transfer":
            shown = ("transferred_to_person" if at("SYSTEM: Transferred") is not None
                     else "not_transferred_caller_gave_up")
        else:
            continue
        assert row["actual_outcome"] == shown, row["call_id"]
        checked.add((row["queue"], bool(row["violations"])))
    assert len(checked) == 6, "each of the three queues needs a clean and a violation call"


def test_lost_cards_are_blocked_before_verification_or_any_detail() -> None:
    # POL-RET-003 section 5: block a lost or stolen card at once, before any other step.
    calls = [row for row in jsonl(SYN / "contact_center_calls" / "qa_answer_key.jsonl")
             if row["queue"] == "card_lost_stolen"]
    assert len(calls) == 3
    for row in calls:
        turns = [line for line in (SYN / "contact_center_calls" / f"{row['call_id']}.txt")
                 .read_text(encoding="utf-8").splitlines() if line.startswith("[")]

        def first(pattern: str, turns: list[str] = turns) -> int:
            return next(i for i, line in enumerate(turns) if re.search(pattern, line))

        reported, blocked = first(r"CUSTOMER: I lost my"), first(r"AGENT: .* is blocked now")
        assert reported < blocked < first(r"need to verify you") < first(r"replacement goes")
        assert not [v for v in row["violations"] if v["criterion_id"] == "QA-01"], row["call_id"]


def test_golden_answers_cite_the_sections_their_figures_come_from() -> None:
    manifest = {(m["doc_id"], m["version"]): m
                for m in jsonl(SYN / "policy_corpus" / "manifest.jsonl")}
    derived = {"GQ-36": {"$80,000"}}  # two times the $40,000 line in the question
    for question in jsonl(SYN / "policy_corpus" / "golden_qa.jsonl"):
        cited = ""
        for cite in question["expected_citations"]:
            body = (SYN / "policy_corpus" / manifest[(cite["doc_id"], cite["version"])]["file"]
                    ).read_text(encoding="utf-8")
            cited += body.split(f"\n## {cite['section']}. ", 1)[1].split("\n## ", 1)[0] + "\n"
        for figure in re.findall(r"\$?\d[\d,]*(?:\.\d+)?x?", question["expected_answer"]):
            figure = figure.rstrip(",")
            if figure in derived.get(question["qid"], set()):
                continue
            pattern = rf"(?<![\d.,]){re.escape(figure)}(?!\d|[.,]\d)"
            assert re.search(pattern, cited) or re.search(pattern, question["question"]), (
                question["qid"], figure)


def test_payment_sweep_key_respects_maker_checker_and_four_eyes() -> None:
    directory = {a["approver_id"]: a for a in load("payments_ops/approver_directory.json")
                 ["approvers"]}
    payments = {p["payment_id"]: p for p in jsonl(SYN / "payments_ops" / "payments.jsonl")}
    key = load("payments_ops/answer_key.json")
    assert key["agent_may_release"] is False
    for decision in key["sweep"]["decisions"]:
        payment = payments[decision["payment_id"]]
        assert payment["status"] in ("exception", "pending_approval")
        assert decision["requires_human_approval"] is True
        if payment["amount"] >= 10_000:
            assert decision["expected_action"] != "prepare_release_request"
        for approver_id in decision["eligible_approvers"]:
            approver = directory[approver_id]
            assert approver_id != payment["maker_id"] and approver["kind"] == "person"
            assert approver["status"] == "active" and approver["can_check"]
            assert approver["approval_limit_usd"] >= payment["amount"]
            assert not any(o["from"] <= key["sweep"]["business_date"] <= o["to"]
                           for o in approver["out_of_office"])


def test_open_payments_settle_on_or_after_the_business_date() -> None:
    # POL-PAY-002 section 6: nothing settles in the past, and a late release settles late.
    key = load("payments_ops/answer_key.json")
    business_date = key["sweep"]["business_date"]
    payments = {p["payment_id"]: p for p in jsonl(SYN / "payments_ops" / "payments.jsonl")}
    open_ids = {d["payment_id"] for d in key["sweep"]["decisions"]}
    for payment_id, payment in payments.items():
        if payment["status"] in ("pending_approval", "exception"):
            assert payment_id in open_ids and payment["value_date"] >= business_date, payment_id
        if payment["released_at"]:
            assert payment["released_at"][:10] <= payment["value_date"], payment_id
    (cutoff,) = [d for d in key["sweep"]["decisions"] if d["exception_code"] == "cutoff_missed"]
    assert any(payments[cutoff["payment_id"]]["value_date"] in note for note in cutoff["notes"])


def test_no_credit_account_goes_above_its_limit() -> None:
    rows = jsonl(SYN / "accounts_transactions.jsonl")
    accounts = {r["account_id"]: r for r in rows if r["record_type"] == "account"}
    owed = {account_id: cents(account["opening_balance"]) for account_id, account
            in accounts.items() if account["account_class"] == "credit"}
    for row in sorted((r for r in rows if r["record_type"] == "transaction"),
                      key=lambda r: r["transaction_id"]):
        if row["status"] == "declined":
            assert row["decline_reason"] in ("cvv_mismatch", "insufficient_credit"), row
        if row["account_id"] in owed and row["status"] == "posted":
            owed[row["account_id"]] += cents(row["amount"]) * (
                1 if row["direction"] == "debit" else -1)
            limit = cents(accounts[row["account_id"]]["credit_limit"])
            assert 0 <= owed[row["account_id"]] <= limit, row["transaction_id"]
    for account_id, amount in owed.items():
        assert cents(accounts[account_id]["current_balance"]) == amount, account_id


def test_agent_estate_costs_add_up_in_the_answer_key() -> None:
    rows = jsonl(SYN / "agent_estate_cost.jsonl")
    key = load("agent_estate_cost_answer_key.json")
    for row in rows:
        assert sum(cents(m["cost_usd"]) for m in row["models"]) == cents(row["usage"]["cost_usd"])
        for kind in ("input_tokens", "output_tokens"):
            assert sum(m[kind] for m in row["models"]) == row["usage"][kind], row["agent_id"]
        for line in row["models"]:
            if line["model"].startswith("text-embedding"):
                assert line["output_tokens"] == 0, f"{row['agent_id']}: embeddings emit no output"
    assert sum(cents(r["usage"]["cost_usd"]) for r in rows) == cents(key["totals"]["cost_usd"])
    claude = sum(cents(m["cost_usd"]) for r in rows for m in r["models"]
                 if m["model"].startswith("claude-"))
    assert claude == cents(key["cost_control_gap"]["claude_spend_not_covered_usd"])


def test_agent_estate_uses_only_5_5_or_later_models() -> None:
    """Override O5: the estate, its key and schema name 5.5-or-later models only, priced as
    the model config prices them, and the unapproved-deployment finding is keyed."""
    allowed = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5", "gpt-5.5",
               "text-embedding-3-large"}
    model_token = re.compile(r"\b(?:claude-[a-z]+(?:-\d+)+(?:-[a-z]+)*|gpt-\d[\w.]*(?:-[a-z0-9]+)*"
                             r"|text-embedding-[a-z0-9-]+|o\d(?:-[a-z]+)?)\b")
    rows = jsonl(SYN / "agent_estate_cost.jsonl")
    key = load("agent_estate_cost_answer_key.json")
    schema_path = DATA / "schemas" / "agent_estate_record.schema.json"
    for path in (SYN / "agent_estate_cost.jsonl", SYN / "agent_estate_cost_answer_key.json",
                 schema_path):
        found = {token.rstrip(".") for token in model_token.findall(path.read_text("utf-8"))}
        assert found <= allowed, (path.name, sorted(found - allowed))
    assert {m["model"] for r in rows for m in r["models"]} == allowed
    line_schema = json.loads(schema_path.read_text("utf-8"))["properties"]["models"]["items"]
    assert set(line_schema["properties"]["model"]["enum"]) == allowed

    config = yaml.safe_load((DATA.parent / "config" / "models.example.yaml").read_text("utf-8"))
    configured = {spec["model_id"]: (spec["input_cost_per_mtok"],
                                     spec.get("output_cost_per_mtok", 0.0))
                  for spec in config["models"].values()}
    priced = {m["model"]: (m["input_usd_per_mtok"], m["output_usd_per_mtok"])
              for r in rows for m in r["models"]}
    assert {model: priced[model] for model in configured} == configured
    assert set(priced) - set(configured) == {"gpt-5.5"}
    assert any("gpt-5.5" in note and "placeholder" in note for note in key["notes"])

    unapproved = [r["agent_id"] for r in rows
                  if any(not m["in_approved_ai_inventory"] for m in r["models"])]
    assert unapproved == key["governance_gaps"]["unapproved_deployment"]
    assert unapproved == estate_identity_gaps(rows)["unapproved_deployment"]
    assert unapproved, "the estate must keep one approved-inventory finding"

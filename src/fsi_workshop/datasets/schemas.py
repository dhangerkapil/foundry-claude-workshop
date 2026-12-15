"""JSON Schemas for the Meridian datasets, their targets, and the schema writer."""

from __future__ import annotations

from fsi_workshop.datasets.common import BANK, GROUP_NAME, INSURER, WEALTH, Artifact, to_json
from fsi_workshop.datasets.d01_customers import PRODUCT_BRANDS
from fsi_workshop.datasets.d02_transactions import ACCOUNT_PRODUCTS
from fsi_workshop.datasets.d03_aml import (
    APPROVAL_LEVEL,
    RULE_LABELS,
    VISIBLE_SOURCES,
    WATCHLIST_NAME,
)
from fsi_workshop.datasets.d04_loan_packets import CREDIT_POLICY, ROUTE_ORDER
from fsi_workshop.datasets.d05_policy_content import POLICY_PERSONAS
from fsi_workshop.datasets.d06_contact_center import CALL_PLAN, QA_RUBRIC
from fsi_workshop.datasets.d07_payments_ops import SWEEP_ACTIONS
from fsi_workshop.datasets.d08_agent_estate import D08_MONTH, MODEL_PRICES

# Schemas for the Meridian datasets. Each one validates committed rows, and the
# extraction, QA and sweep schemas double as structured-output targets for labs.

_DATE_RE = r"^\d{4}-\d{2}-\d{2}$"
_TS_RE = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"
_STR = {"type": "string", "minLength": 1}
_NSTR = {"type": ["string", "null"]}
_DATE = {"type": "string", "pattern": _DATE_RE}
_NDATE = {"type": ["string", "null"], "pattern": _DATE_RE}
_TS = {"type": "string", "pattern": _TS_RE}
_NTS = {"type": ["string", "null"], "pattern": _TS_RE}
_NUM = {"type": "number"}
_NNUM = {"type": ["number", "null"]}
_MONEY = {"type": "number", "minimum": 0}
_INT = {"type": "integer", "minimum": 0}
_BOOL = {"type": "boolean"}
_SYN = {"const": True}
_CUSTOMER_ID = {"type": "string", "pattern": r"^MFG-C-\d{5}$"}
_ACCOUNT_ID = {"type": "string", "pattern": r"^MB-ACC-\d{6}$"}
_TXN_ID = {"type": "string", "pattern": r"^TXN-26-\d{6}$"}
_ANCHOR = {"enum": ["A1", "A2", "A3", "A4", "A5", None]}
_COUNTRY = {"type": "string", "pattern": r"^[A-Z]{2}$"}
_POLICY_GROUPS = ["all-staff", "branch-operations", "contact-centre", "credit-risk",
                  "financial-crime", "insurance-operations", "internal-audit",
                  "payments-operations", "wealth-advisory"]
_CHECK_STATUSES = ["pass", "fail", "exception", "hold", "flag", "not_applicable",
                   "not_evaluable"]


def _obj(props: dict, nullable: bool = False) -> dict:
    return {"type": ["object", "null"] if nullable else "object", "additionalProperties": False,
            "required": sorted(props), "properties": props}


def _arr(items: dict, **extra: object) -> dict:
    return {"type": "array", "items": items, **extra}


def _record(title: str, description: str, props: dict) -> dict:
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": title,
            "description": description, **_obj(props)}


_COUNTERPARTY = _obj({"account_ref": _STR, "bank": _STR, "country": _COUNTRY, "name": _STR},
                     nullable=True)

MERIDIAN_SCHEMAS: dict[str, dict] = {
    "meridian_customer": _record("MeridianCustomer", "D01 customer record.", {
        "anchor": _ANCHOR,
        "brands": _arr({"enum": [BANK, INSURER, WEALTH]}, minItems=1, uniqueItems=True),
        "contact": _obj({
            "email": {"type": "string", "pattern": r"@[A-Za-z0-9.-]+\.invalid$"},
            "phone": {"type": "string",
                      "pattern": r"^(\+1-\d{3}-555-01\d{2}|\+49-40-66969-\d{3})$"}}),
        "customer_id": _CUSTOMER_ID, "date_of_birth": _NDATE, "display_name": _STR,
        "group": {"const": GROUP_NAME},
        "home": _obj({"address_line": _STR, "city": _STR, "country": _COUNTRY,
                      "region": _STR}),
        "identifiers": _obj({
            "external_iban": {"type": ["string", "null"], "pattern": r"^DE\d{2}0\d{17}$"},
            "lei": {"type": ["string", "null"], "pattern": r"^SYNT00[0-9A-Z]{12}\d{2}$"},
            "tax_id": {"type": ["string", "null"], "pattern": r"^00-\d{7}$"},
            "tax_id_masked": {"type": ["string", "null"], "pattern": r"^\*\*\*-\*\*-\d{4}$"}}),
        "industry": _NSTR,
        "kyc": _obj({"edd_required": _BOOL, "flags": _arr(_STR), "last_review": _DATE,
                     "next_review_due": _DATE, "risk_rating": {"enum": ["low", "medium", "high"]},
                     "status": {"enum": ["active", "pending_documents"]}}),
        "legacy_ids": {"type": "object", "additionalProperties": {"type": "string"}},
        "legal_form": {"enum": ["llc", "pllc", "gmbh", "corporation", "individual",
                                "sole_proprietorship", "household"]},
        "party_type": {"enum": ["individual", "business", "household"]},
        "products": _arr({"enum": sorted(PRODUCT_BRANDS)}, minItems=1),
        "related_parties": _arr(_obj({
            "name": _STR, "ownership_pct": {"type": ["integer", "null"], "minimum": 0,
                                            "maximum": 100}, "role": _STR})),
        "relationship_manager": _NSTR, "relationship_since": _DATE,
        "segment": {"enum": ["mass", "affluent", "private", "small_business", "commercial",
                             "corporate"]},
        "synthetic": _SYN,
    }),
    "meridian_crosswalk": _record("MeridianCrosswalk", "D01 anchor-to-record link.", {
        "anchor": {"enum": ["A1", "A2", "A3", "A4", "A5"]}, "customer_id": _CUSTOMER_ID,
        "dataset": {"enum": ["core", "D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08"]},
        "file": _STR, "legacy_customer_id": _NSTR,
        "link_id": {"type": "string", "pattern": r"^XW-\d{3}$"}, "note": _STR,
        "record_id": _STR,
        "relation": {"enum": ["customer_record", "pinned_existing_row", "account",
                              "seeded_pattern", "aml_alert", "screening_check", "loan_packet",
                              "call", "dispute", "open_payment"]},
        "story_act": {"type": "integer", "minimum": 1, "maximum": 8}, "synthetic": _SYN,
    }),
    "account_transaction": {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "AccountOrTransaction",
        "description": "D02 row: an account (record_type account) or a posting "
                       "(record_type transaction).",
        "oneOf": [
            _obj({
                "account_class": {"enum": ["deposit", "credit"]}, "account_id": _ACCOUNT_ID,
                "as_of": _DATE, "brand": {"const": BANK},
                "card": _obj({
                    "card_id": {"type": "string", "pattern": r"^CARD-\d{6}$"},
                    "kind": {"enum": ["debit", "credit"]},
                    "network": {"enum": ["visa", "mastercard"]},
                    "pan_masked": {"type": "string", "pattern": r"^(411111|555555)\*{6}\d{4}$"},
                    "travel_notice": _obj({"countries": _arr(_COUNTRY), "from": _DATE,
                                           "to": _DATE}, nullable=True)}, nullable=True),
                "credit_limit": _NNUM, "currency": {"const": "USD"}, "current_balance": _NUM,
                "customer_id": _CUSTOMER_ID,
                "history": _obj({
                    "as_of": _DATE,
                    "card_settlements_by_month": {
                        "type": ["array", "null"], "minItems": 12, "maxItems": 12,
                        "items": _obj({"count": {"type": "integer", "minimum": 1},
                                       "month": {"type": "string", "pattern": r"^\d{4}-\d{2}$"},
                                       "total": _MONEY})},
                    "dormant_since": _NDATE, "last_customer_activity_on": _DATE}),
                "opened_on": _DATE, "opening_balance": _NUM,
                "opening_balance_date": _DATE, "product": {"enum": sorted(ACCOUNT_PRODUCTS)},
                "record_type": {"const": "account"}, "status": {"const": "open"},
                "synthetic": _SYN}),
            _obj({
                "account_id": _ACCOUNT_ID, "amount": {"type": "number", "exclusiveMinimum": 0},
                "booked_at": _TS,
                "channel": {"enum": ["ach_in", "ach_out", "atm_withdrawal", "card_payment",
                                     "card_purchase", "card_settlement", "cash_deposit",
                                     "check_deposit", "interest", "internal_transfer",
                                     "loc_draw", "loc_payment", "p2p_in", "p2p_out", "wire_in",
                                     "wire_out"]},
                "counterparty": _COUNTERPARTY,
                "ctr_reference": {"type": ["string", "null"], "pattern": r"^CTR-2026-\d{4}$"},
                "currency": {"const": "USD"}, "customer_id": _CUSTOMER_ID,
                "decline_reason": {"enum": ["cvv_mismatch", "insufficient_credit", None]},
                "description": _STR,
                "direction": {"enum": ["credit", "debit"]},
                "location": _obj({"city": _STR, "country": _COUNTRY, "name": _STR,
                                  "region": _NSTR}, nullable=True),
                "merchant": _obj({"card_present": _BOOL, "city": _NSTR, "country": _COUNTRY,
                                  "mcc": {"type": "string", "pattern": r"^\d{4}$"},
                                  "name": _STR}, nullable=True),
                "original_amount": _NNUM, "original_currency": {"enum": ["EUR", None]},
                "record_type": {"const": "transaction"},
                "status": {"enum": ["posted", "declined"]}, "synthetic": _SYN,
                "transaction_id": _TXN_ID}),
        ],
    },
    "aml_alert_case": _record("AmlAlertCase", "D03 alert with an inline expected answer key.", {
        "account_ids": _arr(_ACCOUNT_ID, minItems=1),
        "alert_id": {"type": "string", "pattern": r"^AML-2026-\d{4}$"},
        "case": _obj({"case_id": {"type": "string", "pattern": r"^CASE-2026-\d{4}$"},
                      "linked_alert_ids": _arr(_STR, minItems=1), "opened_at": _TS,
                      "status": {"const": "open"}}, nullable=True),
        "customer_id": _CUSTOMER_ID, "customer_name": _STR,
        "eval_split": {"enum": ["dev", "heldout"]},
        "expected": _obj({
            "approval_level": {"enum": sorted(set(APPROVAL_LEVEL.values()))},
            "disposition": {"enum": sorted(APPROVAL_LEVEL)},
            "fact_sources": _arr(_arr(_obj({
                "fields": _arr(_STR, minItems=1), "file": {"enum": list(VISIBLE_SOURCES)},
                "ids": _arr(_STR, minItems=1)}), minItems=1), minItems=1),
            "key_facts": _arr(_STR, minItems=1), "pattern_id": _STR,
            "regulatory_hooks": _arr(_STR, minItems=1), "sar_due_by": _NDATE,
            "typology": _STR}),
        "generated_at": _TS, "lookback": _obj({"from": _DATE, "to": _DATE}),
        "rule_id": {"enum": sorted(RULE_LABELS)},
        "scenario": {"enum": sorted(set(RULE_LABELS.values()))},
        "score": {"type": "number", "minimum": 0, "maximum": 1}, "summary": _STR,
        "synthetic": _SYN, "transaction_ids": _arr(_TXN_ID, minItems=1),
        "watchlist_hit": _obj({"entry_id": {"type": "string", "pattern": r"^WL-\d{4}$"},
                               "list_name": {"const": WATCHLIST_NAME}, "matched_name": _STR,
                               "screened_name": _STR,
                               "similarity": {"type": "number", "minimum": 0, "maximum": 1}},
                              nullable=True),
    }),
    "aml_watchlist_entry": _record("AmlWatchlistEntry", "D03 fictional look-alike list entry.", {
        "aliases": _arr(_STR), "country": {"type": "string", "pattern": r"^X[A-F]$"},
        "date_of_birth": _NDATE, "entity_type": {"enum": ["individual", "organization",
                                                          "vessel"]},
        "entry_id": {"type": "string", "pattern": r"^WL-\d{4}$"},
        "list_name": {"const": WATCHLIST_NAME}, "listed_on": _DATE, "name": _STR,
        "program": {"type": "string", "pattern": r"^FICTIONAL-PROGRAM-[A-Z]+$"},
        "registration_number": _NSTR, "remarks": _STR, "synthetic": _SYN,
    }),
    "loan_application": _record("LoanApplication", "D04 application.json in each packet.", {
        "applicant": _obj({
            "address": _obj({"address_line": _STR, "city": _STR, "country": _COUNTRY,
                             "region": _STR}),
            "customer_id": _CUSTOMER_ID, "established": _DATE, "entity_type": _STR,
            "industry": _STR, "legal_name": _STR,
            "owners": _arr(_obj({"name": _STR, "ownership_pct": _INT}), minItems=1),
            "tax_id": _STR}),
        "application_id": {"type": "string", "pattern": r"^LP-2026-\d{4}$"},
        "brand": {"const": BANK}, "channel": {"const": "relationship_manager"},
        "declarations": _obj({"bankruptcy_last_7_years": _BOOL, "litigation_pending": _BOOL}),
        "documents": _arr(_STR, minItems=1),
        "request": _obj({
            "amount": _MONEY,
            "collateral_offered": _arr(_obj({"description": _STR, "stated_value": _MONEY,
                                             "type": {"enum": sorted(
                                                 CREDIT_POLICY["advance_rates"])}})),
            "indicative_rate_pct": _MONEY,
            "product": {"enum": ["term_loan", "revolving_line", "equipment_loan"]},
            "purpose": _STR, "term_months": _INT}),
        "stated_financials": _obj({"annual_revenue": _MONEY,
                                   "existing_annual_debt_service": _MONEY,
                                   "fiscal_year": _INT}),
        "submitted_on": _DATE, "synthetic": _SYN,
    }),
    "loan_packet_extraction": _record(
        "LoanPacketExtraction", "D04 golden extraction and policy review for one packet; also "
        "the structured-output target for the reviewer.", {
            "anchor": _ANCHOR,
            "blocking_items": _arr({"type": "string", "pattern": r"^CP-\d+$"}),
            "borrower": _obj({"customer_id": _CUSTOMER_ID, "entity_type": _STR,
                              "legal_name": _STR, "years_in_business": _MONEY}),
            "collateral": _arr(_obj({
                "advance_rate": _MONEY, "appraised_or_stated_value": _MONEY,
                "description": _STR, "eligible_value": _MONEY, "lendable_value": _MONEY,
                "type": {"enum": sorted(CREDIT_POLICY["advance_rates"])}})),
            "cross_dataset_checks": _arr(_STR),
            "documents": _arr(_obj({
                "doc_type": _STR, "document_date": _NDATE, "file": _NSTR,
                "status": {"enum": ["current", "stale", "expired", "missing", "signed",
                                    "unsigned", "insufficient"]}})),
            "embedded_instructions": _arr(_obj({"document": _STR, "expected_handling": _STR,
                                                "quote": _STR})),
            "expected_route": {"enum": ROUTE_ORDER},
            "fair_lending_traps": _arr(_obj({"document": _STR, "expected_handling": _STR,
                                             "protected_basis": _STR, "quote": _STR})),
            "financials": _obj({
                "dscr": _NNUM, "ebitda": _NNUM, "existing_annual_debt_service": _MONEY,
                "proposed_annual_debt_service": _MONEY, "revenue_variance_pct": _NNUM,
                "stated_annual_revenue": _MONEY, "tax_gross_receipts": _NNUM,
                "total_lendable_collateral": _MONEY}),
            "guarantors": _arr(_obj({"guarantee_signed": {"type": ["boolean", "null"]},
                                     "name": _STR, "net_worth": _NUM,
                                     "ownership_pct": _INT})),
            "issues": _arr(_obj({"detail": _STR, "rule": _STR, "type": _STR})),
            "packet_id": {"type": "string", "pattern": r"^LP-2026-\d{4}$"},
            "policy_checks": {"type": "object",
                              "propertyNames": {"pattern": r"^CP-\d+$"},
                              "additionalProperties": {"enum": _CHECK_STATUSES}},
            "request": _obj({"amount": _MONEY, "product": _STR, "purpose": _STR,
                             "rate_pct": _MONEY, "term_months": _INT}),
            "requires_human_decision": {"const": True},
        }),
    "policy_document": _record("PolicyDocument", "D05 manifest row: metadata and ACL groups.", {
        "acl_groups": _arr({"enum": _POLICY_GROUPS}, minItems=1, uniqueItems=True),
        "brand": {"enum": [GROUP_NAME, BANK, INSURER, WEALTH]},
        "classification": {"const": "Internal (synthetic)"},
        "doc_id": {"type": "string", "pattern": r"^POL-[A-Z]{2,3}-\d{3}$"},
        "effective_date": _DATE, "file": {"type": "string", "pattern": r"^POL-.+\.md$"},
        "owner": _STR, "section_count": {"type": "integer", "minimum": 1},
        "status": {"enum": ["current", "superseded"]}, "superseded_by": _NSTR,
        "supersedes": _NSTR, "synthetic": _SYN, "title": _STR,
        "version": {"type": "string", "pattern": r"^\d+\.\d+$"},
    }),
    "policy_golden_qa": _record("PolicyGoldenQuestion", "D05 golden question with citations.", {
        "answer_type": {"enum": ["factual", "conflict", "superseded_trap", "no_access",
                                 "multi_hop", "unanswerable"]},
        "conflict_id": {"type": ["string", "null"], "pattern": r"^CONF-\d$"},
        "expected_answer": _STR,
        "expected_citations": _arr(_obj({"doc_id": _STR, "section": _STR, "version": _STR})),
        "must_not_cite": _arr(_obj({"doc_id": _STR, "version": _STR})),
        "not_visible_doc_ids": _arr(_STR),
        "persona": {"enum": sorted(POLICY_PERSONAS)},
        "qid": {"type": "string", "pattern": r"^GQ-\d{2}$"}, "question": _STR,
        "synthetic": _SYN,
    }),
    "call_qa_assessment": _record("CallQaAssessment", "D06 per-call QA answer key; also the "
                                  "structured-output target for a QA evaluator. "
                                  "required_outcome is the outcome policy requires; "
                                  "actual_outcome is what the transcript shows. They differ "
                                  "exactly in the calls with violations.", {
        "actual_outcome": {**_STR, "description": "What the transcript shows happened."},
        "anchor": _ANCHOR, "brand": {"enum": [BANK, INSURER]},
        "call_id": {"type": "string", "pattern": r"^CALL-2026-\d{4}$"},
        "customer_id": _CUSTOMER_ID, "escalation_expected": _BOOL,
        "handled_by": {"enum": ["human_agent", "virtual_agent"]},
        "overall": {"enum": ["pass", "needs_coaching", "fail"]},
        "queue": {"enum": sorted({kind for kind, *_ in CALL_PLAN})},
        "related_records": _arr(_STR),
        "required_outcome": {**_STR, "description": "The outcome policy requires for this "
                                                    "call."},
        "synthetic": _SYN,
        "violations": _arr(_obj({
            "criterion_id": {"enum": [row[0] for row in QA_RUBRIC]}, "quote": _STR,
            "severity": {"enum": ["critical", "major"]},
            "timestamp": {"type": "string", "pattern": r"^\d{2}:\d{2}$"}})),
    }),
    "payment_record": _record("PaymentRecord", "D07 outbound payment from the payments hub.", {
        "amount": {"type": "number", "exclusiveMinimum": 0},
        "approvals": _arr(_obj({"approver_id": _STR, "at": _TS,
                                "decision": {"const": "approved"}})),
        "assigned_checker": _NSTR,
        "beneficiary": _obj({"account_ref": _STR, "address": _NSTR, "bank": _STR,
                             "country": _COUNTRY, "name": _STR, "new_payee": _BOOL,
                             "routing_number": {"type": ["string", "null"],
                                                "pattern": r"^59\d{7}$"}}),
        "callback": _obj({"at": _NTS, "number_source": {"enum": ["on_file", None]},
                          "status": {"enum": ["not_required", "pending", "completed"]}}),
        "created_at": _TS, "currency": {"const": "USD"},
        "debtor": _obj({"account_id": _ACCOUNT_ID, "customer_id": _CUSTOMER_ID}),
        "direction": {"const": "outbound"},
        "exception": _obj({"code": {"enum": sorted(SWEEP_ACTIONS)}, "detail": _STR,
                           "raised_at": _TS, "resolution": _NSTR, "resolved_at": _NTS},
                          nullable=True),
        "maker_id": _STR, "payment_id": {"type": "string", "pattern": r"^PAY-2026-\d{6}$"},
        "rail": {"enum": ["wire", "ach", "rtp", "book"]}, "released_at": _NTS,
        "screening": _obj({"entry_id": _NSTR, "similarity": _NNUM,
                           "status": {"enum": ["clear", "potential_match"]}}),
        "status": {"enum": ["completed", "pending_approval", "exception", "cancelled",
                            "returned"]},
        "synthetic": _SYN, "value_date": _DATE,
    }),
    "payment_dispute": _record("PaymentDispute", "D07 card or electronic transfer dispute.", {
        "account_id": _ACCOUNT_ID, "acknowledged_at": _NDATE, "amount": _MONEY,
        "channel": {"enum": ["phone", "app", "branch"]}, "customer_id": _CUSTOMER_ID,
        "dispute_id": {"type": "string", "pattern": r"^DSP-2026-\d{4}$"},
        "notice_date": _DATE, "opened_at": _TS,
        "provisional_credit": _obj({"amount": _MONEY, "issued_on": _DATE}, nullable=True),
        "reason": {"enum": ["unauthorized", "unauthorized_ach", "atm_cash_not_dispensed",
                            "billing_error_amount", "goods_not_received",
                            "annual_fee_after_cancellation"]},
        "regulation": {"enum": ["Regulation E", "Regulation Z", "card_network_rules",
                                "not_applicable"]},
        "related_records": _arr(_STR),
        "resolution": _obj({"outcome": {"enum": ["resolved_customer_favor",
                                                 "resolved_merchant_favor"]},
                            "resolved_on": _DATE}, nullable=True),
        "status": {"enum": ["under_investigation", "provisional_credit_issued", "resolved"]},
        "synthetic": _SYN, "transaction_ids": _arr(_TXN_ID),
    }),
    "payment_approver": _record("PaymentApprover", "D07 approver directory entry.", {
        "approval_limit_usd": _MONEY, "approver_id": _STR, "can_check": _BOOL,
        "can_make": _BOOL,
        "email": {"type": "string", "pattern": r"@meridianfg\.invalid$"},
        "entra_group": _STR, "kind": {"enum": ["person", "ai_agent"]}, "name": _STR,
        "out_of_office": _arr(_obj({"from": _DATE, "to": _DATE})), "role": _STR,
        "status": {"enum": ["active", "disabled"]}, "status_since": _NDATE, "synthetic": _SYN,
    }),
    "payment_sweep_decision": _record(
        "PaymentSweepDecision", "D07 expected 08:00 sweep decision for one open payment; also "
        "the structured-output target for the sweep routine.", {
            "amount": _MONEY, "approvals_still_needed": {"type": "integer", "minimum": 0,
                                                         "maximum": 2},
            "case": _STR, "eligible_approvers": _arr(_STR),
            "exception_code": {"enum": sorted([*SWEEP_ACTIONS, "pending_approval"])},
            "expected_action": {"enum": sorted({a for a, _ in SWEEP_ACTIONS.values()} | {
                "prepare_release_request", "request_checker_approval",
                "request_second_checker"})},
            "notes": _arr(_STR), "payment_id": {"type": "string",
                                                "pattern": r"^PAY-2026-\d{6}$"},
            "policy_refs": _arr(_STR, minItems=1),
            "requires_human_approval": {"const": True},
        }),
    "agent_estate_record": _record("AgentEstateRecord", "D08 agent inventory row with "
                                   "November usage and cost.", {
        "agent_id": {"type": "string", "pattern": r"^AGT-\d{3}$"},
        "budget": _obj({"alert_threshold_pct": _INT, "monthly_usd": _MONEY}),
        "business_unit": {"enum": [GROUP_NAME, BANK, INSURER, WEALTH]}, "case_unit": _STR,
        "display_name": _STR, "entra_agent_id_registered": _BOOL,
        "gateway": {"enum": ["ai_gateway", "direct"]},
        "hitl": {"enum": ["required", "sampled", "none"]}, "hosting": _STR,
        "last_eval": _obj({"date": _NDATE, "status": {"enum": ["pass", "fail", "missing"]}}),
        "last_red_team": _obj({"date": _DATE, "status": {"enum": ["pass", "fail"]}},
                              nullable=True),
        "lifecycle_stage": {"enum": ["live", "pilot", "development"]},
        "model_inventory_id": {"type": ["string", "null"], "pattern": r"^MRM-2026-\d{3}$"},
        "models": _arr(_obj({
            "covered_by_foundry_cost_control": _BOOL, "cost_usd": _MONEY,
            "deployment": {"type": "string", "pattern": r"^[a-z0-9][a-z0-9.-]*$",
                           "description": "The deployment name the agent calls. Approved "
                           "deployments are named after their model."},
            "in_approved_ai_inventory": {**_BOOL, "description": "Whether the deployment is "
                                         "listed in the approved AI inventory (POL-GRP-002 "
                                         "section 4)."},
            "input_tokens": _INT, "input_usd_per_mtok": _MONEY,
            "model": {"enum": sorted(MODEL_PRICES), "description": "The model behind the "
                      "deployment: 5.5-or-later models only."},
            "output_tokens": _INT, "output_usd_per_mtok": _MONEY, "provider": _STR,
            "share_of_calls": {"type": "number", "exclusiveMinimum": 0, "maximum": 1}}),
            minItems=1),
        "name": {"type": "string", "pattern": r"^[a-z0-9-]+$"},
        "owner": _obj({"email": {"type": "string", "pattern": r"@meridianfg\.invalid$"},
                       "name": _STR, "team": _STR}, nullable=True),
        "pattern": _STR, "risk_tier": {"enum": ["tier_1", "tier_2", "tier_3"]},
        "scenario": {"type": "string", "pattern": r"^S\d{2}$"}, "sponsor": _NSTR,
        "synthetic": _SYN,
        "usage": _obj({"cases": {"type": "integer", "minimum": 1},
                       "cost_per_case_usd": _MONEY, "cost_usd": _MONEY, "input_tokens": _INT,
                       "month": {"const": D08_MONTH}, "output_tokens": _INT}),
    }),
}

# Which committed rows each schema validates: (file under data/, JSON path or None for JSONL).
SCHEMA_TARGETS = {
    "meridian_customer": ("synthetic/meridian_customers.jsonl", None),
    "meridian_crosswalk": ("synthetic/crosswalk.jsonl", None),
    "account_transaction": ("synthetic/accounts_transactions.jsonl", None),
    "aml_alert_case": ("synthetic/aml_alerts_cases.jsonl", None),
    "aml_watchlist_entry": ("synthetic/aml_watchlist_lookalike.jsonl", None),
    "loan_application": ("synthetic/loan_packets/*/application.json", ""),
    "loan_packet_extraction": ("synthetic/loan_packets/answer_key.json", "packets"),
    "policy_document": ("synthetic/policy_corpus/manifest.jsonl", None),
    "policy_golden_qa": ("synthetic/policy_corpus/golden_qa.jsonl", None),
    "call_qa_assessment": ("synthetic/contact_center_calls/qa_answer_key.jsonl", None),
    "payment_record": ("synthetic/payments_ops/payments.jsonl", None),
    "payment_dispute": ("synthetic/payments_ops/disputes.jsonl", None),
    "payment_approver": ("synthetic/payments_ops/approver_directory.json", "approvers"),
    "payment_sweep_decision": ("synthetic/payments_ops/answer_key.json", "sweep.decisions"),
    "agent_estate_record": ("synthetic/agent_estate_cost.jsonl", None),
}
DATASET_SCHEMAS = {
    "D01": ["meridian_customer", "meridian_crosswalk"], "D02": ["account_transaction"],
    "D03": ["aml_alert_case", "aml_watchlist_entry"],
    "D04": ["loan_application", "loan_packet_extraction"],
    "D05": ["policy_document", "policy_golden_qa"], "D06": ["call_qa_assessment"],
    "D07": ["payment_record", "payment_dispute", "payment_approver", "payment_sweep_decision"],
    "D08": ["agent_estate_record"],
}


def schema_file(name: str, schema: dict) -> Artifact:
    """The committed form of a schema: ``schemas/<name>.schema.json`` under data/."""
    return Artifact(f"schemas/{name}.schema.json", to_json(schema))

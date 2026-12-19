"""Failure-focused tests for the Knowledge/IQ evidence boundary."""

import json
from copy import deepcopy

import pytest

from fsi_workshop.knowledge_iq import (
    acl_filter,
    confidence_gate,
    ground_loan_fields,
    policy_documents,
    scoped_web_results,
    search_result_blocks,
    validate_principal_id,
)

# Synthetic object IDs, never real directory identities.
USER = "11111111-1111-4111-8111-111111111111"
GROUP = "22222222-2222-4222-8222-222222222222"


def policy(**changes):
    return {
        "synthetic": True, "status": "current", "file": "POL-TEST-001_v1.0.md",
        "doc_id": "POL-TEST-001", "title": "Synthetic test policy", "version": "1.0",
        "acl_groups": ["all-staff"], **changes,
    }


def retrieval(**changes):
    return {
        "references": [{"type": "searchIndex", "id": "0", "docKey": "policy-1",
                        "sourceData": {"source": "synthetic-policy/POL-TEST-001_v1.0.md"}}],
        "response": [{"role": "assistant", "content": [{"type": "text", "text": json.dumps([
            {"ref_id": "0", "title": "Synthetic policy", "content": "A supervisor reviews exceptions."}
        ])}]}],
        **changes,
    }


def field(**changes):
    return {"type": "number", "valueNumber": 650000, "confidence": 0.98,
            "source": "D(1,1,1,2,1,2,2,1,2)", **changes}


@pytest.mark.parametrize("bad", ["", "all-staff", "' or true or '", "0" * 32,
                                 "00000000-0000-0000-0000-000000000000", None])
def test_acl_refuses_missing_or_injectable_principal(bad):
    with pytest.raises(ValueError):
        validate_principal_id(bad)


def test_acl_is_fail_closed_and_filter_applies_to_both_principal_types():
    assert acl_filter() == "false"
    expression = acl_filter(USER, [GROUP, GROUP])
    assert expression == f"(acl_users/any(p: p eq '{USER}') or acl_groups/any(p: p eq '{GROUP}'))"
    with pytest.raises(ValueError):
        acl_filter(USER, user_field="acl_users) or true")
    with pytest.raises(ValueError):
        acl_filter(group_ids=GROUP)


def test_policy_mapping_is_complete_and_historic_records_are_explicit():
    texts = {"POL-TEST-001_v1.0.md": "Synthetic policy text"}
    mapped = policy_documents([policy()], texts, {"all-staff": GROUP})
    assert mapped[0]["acl_groups"] == [GROUP]
    assert mapped[0]["id"] == "POL-TEST-001_v1_0"
    assert policy_documents([policy(status="superseded")], texts, {}) == []
    with pytest.raises(ValueError, match="no principal mapping"):
        policy_documents([policy()], texts, {})
    with pytest.raises(ValueError, match="ACL cannot be empty"):
        policy_documents([policy(acl_groups=[])], texts, {})
    with pytest.raises(ValueError, match="synthetic"):
        policy_documents([policy(synthetic=False)], texts, {"all-staff": GROUP})
    with pytest.raises(ValueError, match="basename"):
        policy_documents([policy(file="../policy.md")], texts, {"all-staff": GROUP})


def test_citations_join_only_extractive_evidence_to_returned_references():
    blocks = search_result_blocks(retrieval(), allowed_doc_keys={"policy-1"})
    assert blocks[0]["citations"] == {"enabled": True}
    assert blocks[0]["content"] == [{"type": "text", "text": "A supervisor reviews exceptions."}]
    assert blocks[0]["source"] == "synthetic-policy/POL-TEST-001_v1.0.md"
    assert search_result_blocks({"response": [], "references": []}) == []


def test_citations_refuse_acl_leaks_unmatched_references_and_synthesis():
    with pytest.raises(PermissionError):
        search_result_blocks(retrieval(), allowed_doc_keys={"different-policy"})
    with pytest.raises(ValueError, match="no returned Search reference"):
        search_result_blocks(retrieval(references=[]))
    synthesized = retrieval(response=[{"content": [{"type": "text", "text": "A plausible answer."}]}])
    with pytest.raises(ValueError, match="extractive JSON"):
        search_result_blocks(synthesized)
    duplicated = retrieval()
    duplicated["references"] *= 2
    with pytest.raises(ValueError, match="duplicate"):
        search_result_blocks(duplicated)


def test_citations_do_not_silently_truncate_or_accept_unsupported_reference_types():
    with pytest.raises(ValueError, match="character budget"):
        search_result_blocks(retrieval(), max_chars=10)
    unsupported = retrieval()
    unsupported["references"][0]["type"] = "web"
    with pytest.raises(ValueError, match="Search index"):
        search_result_blocks(unsupported)
    snake = retrieval()
    ref = snake["references"][0]
    ref["doc_key"] = ref.pop("docKey")
    ref["source_data"] = ref.pop("sourceData")
    assert search_result_blocks(snake)[0]["title"] == "Synthetic policy"


@pytest.mark.parametrize("bad_confidence", [None, True, "0.99", -0.1, 1.1, float("nan"), float("inf"), 0.89, 10**1000])
def test_packet_gate_holds_untrusted_confidence(bad_confidence):
    decision = confidence_gate({"Amount": field(confidence=bad_confidence)}, ["Amount"])
    assert not decision["eligible_for_draft"]
    assert decision["requires_human_review"]
    assert decision["reasons"]


def test_packet_gate_does_not_invent_evidence_and_never_approves_credit():
    passed = confidence_gate({"Amount": field()}, ["Amount"])
    assert passed["eligible_for_draft"] and passed["requires_human_review"]
    for changes in [{"source": None}, {"valueNumber": None}, {"valueNumber": True}]:
        assert not confidence_gate({"Amount": field(**changes)}, ["Amount"])["eligible_for_draft"]
    assert not confidence_gate({}, ["Amount"])["eligible_for_draft"]
    with pytest.raises(ValueError):
        confidence_gate({}, [])
    structured = field(type="object", valueObject={"x": field()})
    assert not confidence_gate({"Packet": structured}, ["Packet"])["eligible_for_draft"]
    for malformed in [field(type=[]), field(valueNumber=10**1000)]:
        assert not confidence_gate({"Amount": malformed}, ["Amount"])["eligible_for_draft"]


def test_packet_gate_accepts_valid_zero_false_and_snake_case_values():
    fields = {
        "Late": field(type="boolean", valueBoolean=False),
        "Count": field(type="integer", valueInteger=0),
        "Amount": {"type": "number", "value_number": 0.0, "confidence": 0.9, "source": "D(1)"},
    }
    assert confidence_gate(fields, list(fields))["eligible_for_draft"]


@pytest.mark.parametrize("url", [
    "http://www.sec.gov/a", "https://www.sec.gov.evil.example/a", "https://evil.example/www.sec.gov",
    "https://www.sec.gov@evil.example/a", "https://user@www.sec.gov/a", "https://www.sec.gov:444/a",
    "https://sub.www.sec.gov/a", "https://www.sec.gov./a", "https://www.sec.gov\\@evil.example/a",
    "https://www.sec.gov/\nmalformed", "https://www.sec.gov:invalid/a",
])
def test_web_scope_rejects_spoofed_and_non_https_sources(url):
    assert scoped_web_results([{"url": url, "title": "Claim", "content": "Evidence"}], ["www.sec.gov"]) == []


def test_web_scope_keeps_provenance_deduplicates_and_requires_a_scope():
    result = {"url": "https://www.sec.gov/example", "title": "Synthetic example",
              "snippet": "Illustrative evidence", "published_date": "2026-12-01",
              "effective_date": "2026-12-15"}
    accepted = scoped_web_results([result, result], ["www.sec.gov"])
    assert len(accepted) == 1 and accepted[0]["published_date"] == "2026-12-01"
    assert accepted[0]["content"] == "Illustrative evidence"
    assert accepted[0]["effective_date"] == "2026-12-15"
    for invalid in [[], ["*.sec.gov"], ["https://www.sec.gov"]]:
        with pytest.raises(ValueError):
            scoped_web_results([result], invalid)


def application_fields():
    application = {
        "applicant": {"legal_name": "Synthetic Meridian Borrower"},
        "request": {"amount": 650000},
        "stated_financials": {"annual_revenue": 5400000},
    }
    fields = {
        "ApplicantName": {"type": "string", "valueString": "Synthetic Meridian Borrower", "confidence": 1.0},
        "RequestedAmount": {"type": "number", "valueNumber": 650000.0, "confidence": 1.0},
        "AnnualRevenue": {"type": "number", "valueNumber": 5400000, "confidence": 1.0},
    }
    return application, fields


def test_application_grounding_attaches_real_input_pointers_without_mutation():
    application, fields = application_fields()
    before = deepcopy(fields)
    result = ground_loan_fields(fields, application)
    assert fields == before
    pointers = {"ApplicantName": "/applicant/legal_name", "RequestedAmount": "/request/amount",
                "AnnualRevenue": "/stated_financials/annual_revenue"}
    for name, pointer in pointers.items():
        assert result[name]["source"] == f"D04/LP-2026-0001/application.json#{pointer}"
        assert result[name]["source_origin"] == "application-verified"
        assert result[name]["confidence"] == before[name]["confidence"]
    assert confidence_gate(result, list(pointers))["eligible_for_draft"]
    assert confidence_gate(result, list(pointers))["requires_human_review"]


@pytest.mark.parametrize("tamper", ["changed_number", "coerced_string", "boolean", "missing_value", "missing_application"])
def test_application_grounding_cannot_rescue_a_mismatched_value(tamper):
    application, fields = application_fields()
    fields["RequestedAmount"]["source"] = "D(1)"
    fields["RequestedAmount"]["source_origin"] = "previous-label"
    if tamper == "changed_number":
        fields["RequestedAmount"]["valueNumber"] = 650001
    elif tamper == "coerced_string":
        fields["RequestedAmount"]["valueNumber"] = "650000"
    elif tamper == "boolean":
        application["request"]["amount"] = True
        fields["RequestedAmount"]["valueNumber"] = True
    elif tamper == "missing_value":
        fields["RequestedAmount"].pop("valueNumber")
    else:
        application["request"].pop("amount")
    result = ground_loan_fields(fields, application)
    assert "source" not in result["RequestedAmount"]
    assert "source_origin" not in result["RequestedAmount"]
    assert result["RequestedAmount"]["grounding_check"] != "matched_original_application"
    assert result["RequestedAmount"]["confidence"] == 1.0
    assert not confidence_gate(result, list(fields))["eligible_for_draft"]


def test_application_match_preserves_real_cu_source_and_low_confidence_stays_held():
    application, fields = application_fields()
    fields["ApplicantName"].update(source="D(1)", confidence=0.5)
    result = ground_loan_fields(fields, application)
    assert result["ApplicantName"]["source"] == "D(1)"
    assert "source_origin" not in result["ApplicantName"]
    assert result["ApplicantName"]["application_verified_source"].endswith("#/applicant/legal_name")
    assert result["ApplicantName"]["confidence"] == 0.5
    assert not confidence_gate(result, list(fields))["eligible_for_draft"]


def test_application_grounding_does_not_fill_missing_fields_or_normalize_names():
    application, fields = application_fields()
    fields.pop("AnnualRevenue")
    fields["ApplicantName"]["valueString"] += " "
    result = ground_loan_fields(fields, application)
    assert "AnnualRevenue" not in result
    assert "source" not in result["ApplicantName"]
    assert not confidence_gate(result, ["ApplicantName", "RequestedAmount", "AnnualRevenue"])["eligible_for_draft"]
    with pytest.raises(ValueError, match="original application"):
        ground_loan_fields(fields, application, source="D04/answer_key.json")

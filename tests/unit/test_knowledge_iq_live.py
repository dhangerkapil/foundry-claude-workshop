"""No-network tests of the live adapters' trust and release boundaries."""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest

from fsi_workshop import knowledge_iq_live as live
from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.config import ModelSpec
from fsi_workshop.knowledge_iq import scoped_web_results


@pytest.fixture(autouse=True)
def isolate_live_receipts(monkeypatch):
    """Mocked model output must never replace real ignored live-run evidence."""
    writer = Mock(return_value=None)
    monkeypatch.setattr(live, "write_receipt", writer)
    return writer


@pytest.fixture
def search_stub(monkeypatch):
    """Keep security tests runnable without installing the optional Search SDK."""
    search = ModuleType("azure.search.documents")
    search.SearchClient = Mock()
    knowledge = ModuleType("azure.search.documents.knowledgebases")
    knowledge.KnowledgeBaseRetrievalClient = Mock()
    models = ModuleType("azure.search.documents.knowledgebases.models")
    for name in (
        "KnowledgeBaseRetrievalRequest", "KnowledgeRetrievalMinimalReasoningEffort",
        "KnowledgeRetrievalSemanticIntent", "SearchIndexKnowledgeSourceParams",
    ):
        setattr(models, name, Mock())
    monkeypatch.setitem(sys.modules, "azure.search.documents", search)
    monkeypatch.setitem(sys.modules, "azure.search.documents.knowledgebases", knowledge)
    monkeypatch.setitem(sys.modules, "azure.search.documents.knowledgebases.models", models)
    credential = Mock()
    monkeypatch.setattr(live, "get_credential", credential)
    return search, knowledge, credential


@pytest.mark.parametrize("query", ["retrieve", "visible"])
def test_missing_principals_never_create_a_service_client(monkeypatch, search_stub, query):
    monkeypatch.setenv("AZURE_AI_SEARCH_ENDPOINT", "https://example.search.windows.net")
    search, knowledge, credential = search_stub
    with pytest.raises(PermissionError, match="denied|context"):
        if query == "retrieve":
            live.retrieve_policies("What evidence is required?", [])
        else:
            live.visible_policy_ids([])
    credential.assert_not_called()
    search.SearchClient.assert_not_called()
    knowledge.KnowledgeBaseRetrievalClient.assert_not_called()


@pytest.mark.parametrize("endpoint", [
    "http://example.search.windows.net", "https://example.search.windows.net.evil.example",
    "https://user@example.search.windows.net", "https://example.search.windows.net/path",
    "https://example.search.windows.net?key=value", "https://example.search.windows.net#fragment",
    "https://example.search.windows.net:444", "https://example.search.windows.net:invalid",
    "https://ex\nample.search.windows.net", "https:// example.search.windows.net",
    "https://example\\.search.windows.net",
])
def test_endpoint_validation_rejects_malformed_and_wrong_service_roots(monkeypatch, endpoint):
    monkeypatch.setenv("TEST_IQ_ENDPOINT", endpoint)
    with pytest.raises(ValueError):
        live.service_endpoint("TEST_IQ_ENDPOINT", "search.windows.net")


def retrieval():
    return {
        "references": [{"type": "searchIndex", "id": "0", "docKey": "public-policy"}],
        "response": [{"content": [{"type": "text", "text": json.dumps([
            {"ref_id": "0", "title": "Synthetic policy", "content": "An analyst reviews the evidence."}
        ])}]}],
    }


def test_no_evidence_and_wrong_acl_boundary_stop_before_claude(monkeypatch):
    client_factory = Mock()
    monkeypatch.setattr(live, "workshop_client", client_factory)
    with pytest.raises(ValueError, match="No authorized evidence"):
        live.cited_policy_answer({"references": [], "response": []}, "Question", set())
    with pytest.raises(PermissionError):
        live.cited_policy_answer(retrieval(), "Question", {"another-policy"})
    client_factory.assert_not_called()


@pytest.mark.parametrize("answer", [
    "Plausible uncited answer",
    "The annual gift ceiling is $100 per giver ([1-1]). Cash gifts are excluded ([1-1]).",
])
def test_citationless_answer_is_not_released(monkeypatch, isolate_live_receipts, answer):
    response = SimpleNamespace(
        content=[SimpleNamespace(type="text", text=answer, citations=[])],
        usage=SimpleNamespace(input_tokens=100, output_tokens=20),
        model_dump=Mock(return_value={"role": "assistant", "mocked": True}),
        stop_reason="end_turn",
    )
    client = SimpleNamespace(messages=SimpleNamespace(create=Mock(return_value=response)))
    model = SimpleNamespace(deployment="synthetic-model")
    monkeypatch.setattr(live, "workshop_client", Mock(return_value=(client, model, None)))
    guard = Mock()
    monkeypatch.setattr(live, "BudgetGuard", Mock(return_value=guard))
    with pytest.raises(ValueError, match="no citations"):
        live.cited_policy_answer(retrieval(), "Question", {"public-policy"})
    guard.check_before_request.assert_called_once()
    guard.record.assert_called_once_with(model, response.usage)
    isolate_live_receipts.assert_called_once()
    assert isolate_live_receipts.call_args.args[0] == "last-cited-answer"
    client.messages.create.assert_called_once()
    content = client.messages.create.call_args.kwargs["messages"][0]["content"]
    assert content[0]["citations"] == {"enabled": True}


def test_valid_cited_answer_records_usage_and_returns_the_same_evidence(monkeypatch):
    response = SimpleNamespace(
        content=[SimpleNamespace(type="text", text="A cited explanation", citations=[
            SimpleNamespace(search_result_index=0, source="meridian-policy/public-policy")
        ])],
        usage=SimpleNamespace(input_tokens=100, output_tokens=20),
        model_dump=Mock(return_value={"role": "assistant", "mocked": True}),
        stop_reason="end_turn",
    )
    client = SimpleNamespace(messages=SimpleNamespace(create=Mock(return_value=response)))
    model = SimpleNamespace(deployment="synthetic-model")
    monkeypatch.setattr(live, "workshop_client", Mock(return_value=(client, model, None)))
    guard = Mock()
    guard.usage.as_dict.return_value = {"requests": 1}
    monkeypatch.setattr(live, "BudgetGuard", Mock(return_value=guard))
    answer, usage = live.cited_policy_answer(retrieval(), "Question", {"public-policy"})
    assert answer is response and usage == {"requests": 1}
    guard.check_before_request.assert_called_once()
    guard.record.assert_called_once()


@pytest.fixture
def claude_stub(monkeypatch):
    response = SimpleNamespace(
        content=[SimpleNamespace(type="text", text="Draft for the accountable human reviewer.")],
        usage=SimpleNamespace(input_tokens=120, output_tokens=25),
        model_dump=Mock(return_value={"role": "assistant", "mocked": True}),
        stop_reason="end_turn",
    )
    client = SimpleNamespace(messages=SimpleNamespace(create=Mock(return_value=response)))
    model = SimpleNamespace(deployment="synthetic-model")
    factory = Mock(return_value=(client, model, None))
    monkeypatch.setattr(live, "workshop_client", factory)
    guard = Mock()
    guard.usage.as_dict.return_value = {"requests": 1}
    monkeypatch.setattr(live, "BudgetGuard", Mock(return_value=guard))
    return factory, client, guard, response


@pytest.mark.parametrize("stop_reason", ["max_tokens", "tool_use", None])
def test_incomplete_cited_answer_is_recorded_but_never_released(claude_stub, isolate_live_receipts, stop_reason):
    _, client, guard, response = claude_stub
    response.stop_reason = stop_reason
    response.content[0].citations = [SimpleNamespace(
        search_result_index=0, source="meridian-policy/public-policy"
    )]
    with pytest.raises(ValueError, match="did not finish"):
        live.cited_policy_answer(retrieval(), "Question", {"public-policy"})
    isolate_live_receipts.assert_called_once()
    assert isolate_live_receipts.call_args.args[0] == "last-cited-answer"
    guard.record.assert_called_once()
    request = client.messages.create.call_args.kwargs
    assert request["max_tokens"] == guard.check_before_request.call_args.args[-1] == 2400
    assert "exact question" in request["system"] and "at most 200 words" in request["system"]


@pytest.mark.parametrize("source", [None, "meridian-policy/private-policy"])
def test_citation_to_absent_evidence_is_not_released(claude_stub, source):
    _, _, guard, response = claude_stub
    response.content[0].citations = [SimpleNamespace(search_result_index=0, source=source)]
    with pytest.raises(ValueError, match="does not resolve"):
        live.cited_policy_answer(retrieval(), "Question", {"public-policy"})
    guard.record.assert_called_once()


@pytest.mark.parametrize("index", [None, True, "0", -1, 1])
def test_citation_index_must_identify_a_supplied_result(claude_stub, index):
    _, _, _, response = claude_stub
    response.content[0].citations = [SimpleNamespace(
        search_result_index=index, source="meridian-policy/public-policy"
    )]
    with pytest.raises(ValueError, match="invalid search-result index"):
        live.cited_policy_answer(retrieval(), "Question", {"public-policy"})


def test_citation_index_and_source_must_agree(claude_stub):
    _, _, _, response = claude_stub
    evidence = retrieval()
    evidence["references"].append({"type": "searchIndex", "id": "1", "docKey": "second-policy"})
    content = evidence["response"][0]["content"][0]
    excerpts = json.loads(content["text"])
    excerpts.append({"ref_id": "1", "title": "Second policy", "content": "A second source."})
    content["text"] = json.dumps(excerpts)
    response.content[0].citations = [SimpleNamespace(
        search_result_index=0, source="meridian-policy/second-policy"
    )]
    with pytest.raises(ValueError, match="disagree"):
        live.cited_policy_answer(evidence, "Question", {"public-policy", "second-policy"})


def loan_fields():
    return {
        "ApplicantName": {"type": "string", "valueString": "Synthetic Meridian borrower",
                          "confidence": 0.97, "source": "D(1)"},
        "RequestedAmount": {"type": "number", "valueNumber": 650000,
                            "confidence": 0.96, "source": "D(1)"},
        "AnnualRevenue": {"type": "number", "valueNumber": 5400000,
                          "confidence": 0.95, "source": "D(1)"},
    }


@pytest.mark.parametrize("failure", ["missing_field", "low_confidence", "missing_confidence", "missing_source"])
def test_loan_gate_stops_untrusted_fields_before_constructing_claude(claude_stub, failure):
    factory, client, guard, _ = claude_stub
    fields = loan_fields()
    if failure == "missing_field":
        fields.pop("AnnualRevenue")
    elif failure == "low_confidence":
        fields["AnnualRevenue"]["confidence"] = 0.89
    elif failure == "missing_confidence":
        fields["AnnualRevenue"].pop("confidence")
    else:
        fields["AnnualRevenue"].pop("source")
    result = live.review_loan_fields(fields)
    assert not result["claude_called"]
    assert result["draft"] is None and result["gate"]["requires_human_review"]
    assert result["gate"]["reasons"]
    factory.assert_not_called()
    client.messages.create.assert_not_called()
    guard.check_before_request.assert_not_called()


def test_loan_gate_allows_a_bounded_human_review_draft_with_sources(claude_stub):
    _, client, guard, response = claude_stub
    result = live.review_loan_fields(loan_fields())
    assert result["claude_called"] and result["gate"]["requires_human_review"]
    assert result["draft"] == response.content[0].text
    assert result["usage"] == {"requests": 1}
    request = client.messages.create.call_args.kwargs
    assert "Do not infer protected traits" in request["system"]
    assert "approve or decline credit" in request["system"]
    assert '"source": "D(1)"' in request["messages"][0]["content"]
    assert "at most 200 words" in request["messages"][0]["content"]
    assert request["max_tokens"] == guard.check_before_request.call_args.args[-1] == 2400
    guard.check_before_request.assert_called_once()
    guard.record.assert_called_once()


@pytest.fixture
def packet_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "synthetic_dir", lambda: tmp_path)
    folder = tmp_path / "loan_packets" / "LP-2026-0001"
    folder.mkdir(parents=True)
    (folder / "application.json").write_text(json.dumps({
        "synthetic": True, "application_id": "LP-2026-0001", "documents": ["01-source.txt"],
    }), encoding="utf-8")
    (folder / "01-source.txt").write_text("ORIGINAL SYNTHETIC PACKET EVIDENCE", encoding="utf-8")
    (folder.parent / "answer_key.json").write_text("PRIVATE ANSWER KEY SENTINEL", encoding="utf-8")
    return folder


def test_loan_packet_reads_only_listed_original_documents(packet_directory):
    result = live.loan_packet_text()
    assert "ORIGINAL SYNTHETIC PACKET EVIDENCE" in result
    assert "PUBLIC SYNTHETIC MERIDIAN PACKET" in result
    assert "PRIVATE ANSWER KEY SENTINEL" not in result
    assert "SOURCE FILE: 01-source.txt" in result


@pytest.mark.parametrize("packet_id", ["../LP-2026-0001", "LP-2026-0001/../", "answer_key", "LP-2026-0007"])
def test_loan_packet_rejects_unreserved_or_traversing_packet_ids(packet_id):
    with pytest.raises(ValueError, match="six synthetic D04 packets"):
        live.loan_packet_text(packet_id)


@pytest.mark.parametrize("filename", ["../answer_key.json", "../../unrelated.txt", "answer_key.json"])
def test_loan_packet_refuses_escaped_paths_and_answer_keys(packet_directory, filename):
    (packet_directory / "application.json").write_text(
        json.dumps({"synthetic": True, "documents": [filename]}), encoding="utf-8"
    )
    (packet_directory / "answer_key.json").write_text("PRIVATE ANSWER KEY SENTINEL", encoding="utf-8")
    with pytest.raises(ValueError, match="escaped|answer.key|original|evidence"):
        live.loan_packet_text()


def test_local_provenance_fixture_has_valid_scoped_source_shape():
    fixture = live.local_provenance_fixture()
    vetted = scoped_web_results(fixture, ["policy.meridian.example"])
    assert len(vetted) == len(fixture) == 1
    assert vetted[0]["url"].startswith("https://policy.meridian.example/")
    assert "LOCAL SYNTHETIC EXERCISE" in vetted[0]["title"]
    assert "POL-AML-001" in vetted[0]["content"]


def test_local_provenance_review_cannot_be_mistaken_for_web_iq(claude_stub):
    _, client, guard, _ = claude_stub
    result = live.review_local_provenance()
    assert result["mode"] == "local provenance exercise"
    assert result["web_iq_retrieval"] == "not demonstrated"
    prompt = client.messages.create.call_args.kwargs["messages"][0]["content"]
    assert "LOCAL PROVENANCE EXERCISE ONLY" in prompt
    assert "not web results" in prompt and "Web IQ retrieval: not demonstrated" in prompt
    assert "do not claim a current web search" in prompt
    assert "at most 200 words" in prompt
    assert client.messages.create.call_args.kwargs["max_tokens"] == guard.check_before_request.call_args.args[-1] == 2400
    sources = json.loads(prompt.split("\n", 1)[1])
    assert len(scoped_web_results(sources, ["policy.meridian.example"])) == 1
    guard.check_before_request.assert_called_once()
    guard.record.assert_called_once()


@pytest.mark.parametrize("adapter,receipt", [
    ("loan", "last-loan-review"), ("provenance", "last-local-provenance"),
])
@pytest.mark.parametrize("stop_reason", ["max_tokens", "tool_use", None])
def test_review_draft_requires_completion_after_metering(
    claude_stub, isolate_live_receipts, adapter, receipt, stop_reason,
):
    _, _, guard, response = claude_stub
    response.stop_reason = stop_reason
    with pytest.raises(ValueError, match="did not finish"):
        if adapter == "loan":
            live.review_loan_fields(loan_fields())
        else:
            live.review_local_provenance()
    guard.record.assert_called_once()
    isolate_live_receipts.assert_called_once_with(
        receipt, {"message": response.model_dump.return_value, "usage": {"requests": 1}},
    )


@pytest.mark.parametrize("adapter", ["loan", "provenance"])
@pytest.mark.parametrize("content", [
    [], [SimpleNamespace(type="thinking", thinking="No review text")],
    [SimpleNamespace(type="text", text=" \n\t")],
])
def test_completed_review_still_requires_nonempty_text(
    claude_stub, isolate_live_receipts, adapter, content,
):
    _, _, guard, response = claude_stub
    response.content = content
    with pytest.raises(ValueError, match="no .*review text"):
        if adapter == "loan":
            live.review_loan_fields(loan_fields())
        else:
            live.review_local_provenance()
    guard.record.assert_called_once()
    isolate_live_receipts.assert_called_once()


def test_local_provenance_review_refuses_empty_scoped_evidence(monkeypatch, claude_stub):
    factory, _, _, _ = claude_stub
    monkeypatch.setattr(live, "local_provenance_fixture", lambda: [{
        "url": "https://evil.example/claim", "title": "Out of scope", "content": "Unsupported claim",
    }])
    with pytest.raises(ValueError, match="evidence|source"):
        live.review_local_provenance()
    factory.assert_not_called()


def test_shared_budget_counts_two_adapters_and_blocks_a_third_call(monkeypatch, claude_stub):
    _, client, _, _ = claude_stub
    model = ModelSpec(
        deployment="synthetic-model", model_id="synthetic-model", rpm=20, tpm=20000,
        input_cost_per_mtok=2.0, output_cost_per_mtok=10.0,
        cache_write_cost_per_mtok=2.5, cache_read_cost_per_mtok=0.2,
    )
    monkeypatch.setattr(live, "workshop_client", Mock(return_value=(client, model, None)))
    guard = BudgetGuard(max_usd=1.0, max_requests=2, label="shared-adapter-test")
    live.review_loan_fields(loan_fields(), guard=guard)
    live.review_local_provenance(guard=guard)
    assert guard.usage.requests == 2
    assert guard.usage.input_tokens == 240 and guard.usage.output_tokens == 50
    with pytest.raises(BudgetExceeded, match="request ceiling"):
        live.review_local_provenance(guard=guard)
    assert client.messages.create.call_count == 2


@pytest.fixture
def cu_transport(monkeypatch):
    """All CU requests are fake; no credentials or service can be contacted."""
    import httpx

    monkeypatch.setenv("CONTENT_UNDERSTANDING_ENDPOINT", "https://example.cognitiveservices.azure.com")
    for variable in ("FSI_CU_ANALYZER", "FSI_CU_CHAT_MODEL", "FSI_CU_CHAT_DEPLOYMENT", "FSI_CU_EMBEDDING_DEPLOYMENT"):
        monkeypatch.delenv(variable, raising=False)
    credential = Mock()
    monkeypatch.setattr(live, "get_credential", credential)
    provider = Mock(return_value="mocked-test-token")
    monkeypatch.setattr("azure.identity.get_bearer_token_provider", lambda *_: provider)
    transport = Mock()
    monkeypatch.setattr(httpx, "request", transport)

    def response(body, status=200):
        return httpx.Response(status, json=body, request=httpx.Request("GET", "https://example.test"))

    return transport, response, credential


@pytest.mark.parametrize("model", ["gpt-4.1-mini", "gpt-5", "gpt-5.4", "custom-gpt-5.5", "gpt-5.5\n", ""])
def test_cu_rejects_retired_or_ambiguous_models_before_credentials(monkeypatch, cu_transport, model):
    # Retired IDs here are negative fixtures, never deployment recommendations.
    transport, _, credential = cu_transport
    monkeypatch.setenv("FSI_CU_CHAT_MODEL", model)
    with pytest.raises(ValueError, match="GPT 5.5-or-later"):
        live.analyze_loan_packet("PUBLIC SYNTHETIC TEST PACKET")
    credential.assert_not_called()
    transport.assert_not_called()


@pytest.mark.parametrize("supported", [
    {}, None,
    {"completion": [], "embedding": ["text-embedding-3-large"]},
    {"completion": ["gpt-5.5"], "embedding": []},
    {"completion": "gpt-5.5", "embedding": ["text-embedding-3-large"]},
])
def test_cu_missing_advertised_support_stops_before_analyzer_or_analysis(cu_transport, supported):
    transport, response, _ = cu_transport
    transport.return_value = response({"supportedModels": supported})
    with pytest.raises(RuntimeError, match="Check the analyzer configuration and do not fall back"):
        live.analyze_loan_packet("PUBLIC SYNTHETIC TEST PACKET")
    transport.assert_called_once()
    assert transport.call_args.args[0] == "GET"
    assert "/analyzers/prebuilt-document?" in transport.call_args.args[1]


@pytest.mark.parametrize("existing_models", [
    None, {}, {"completion": "gpt-5.6", "embedding": "text-embedding-3-large"},
    {"completion": "gpt-5.5", "embedding": "unexpected-embedding"},
])
def test_cu_never_updates_or_uses_analyzer_with_unverified_models(cu_transport, existing_models):
    transport, response, _ = cu_transport
    transport.side_effect = [
        response({"supportedModels": {"completion": ["gpt-5.5"], "embedding": ["text-embedding-3-large"]}}),
        response({"models": existing_models}),
    ]
    with pytest.raises(ValueError, match="Existing CU analyzer models differ"):
        live.analyze_loan_packet("PUBLIC SYNTHETIC TEST PACKET")
    assert [call.args[0] for call in transport.call_args_list] == ["GET", "GET"]


@pytest.mark.parametrize("model", ["gpt-5.5", "gpt-5.6", "gpt-6"])
@pytest.mark.parametrize("create_analyzer", [False, True])
def test_cu_only_submits_after_explicit_supported_model_checks(monkeypatch, cu_transport, model, create_analyzer):
    transport, response, _ = cu_transport
    monkeypatch.setenv("FSI_CU_CHAT_MODEL", model)
    monkeypatch.setenv("FSI_CU_CHAT_DEPLOYMENT", "fsiws-cu-selected")
    models = {"completion": model, "embedding": "text-embedding-3-large"}
    responses = [response({"supportedModels": {key: [value] for key, value in models.items()}})]
    if create_analyzer:
        responses.extend([response({}, 404), response({})])
    else:
        responses.append(response({"models": models}))
    responses.append(response({"status": "succeeded", "usage": {"pages": 1}, "result": {"contents": [{"fields": {}}]}}))
    transport.side_effect = responses
    result = live.analyze_loan_packet("PUBLIC SYNTHETIC TEST PACKET")
    assert result["requested_models"] == models
    assert result["usage"] == {"pages": 1}
    methods = [call.args[0] for call in transport.call_args_list]
    assert methods == (["GET", "GET", "PUT", "POST"] if create_analyzer else ["GET", "GET", "POST"])
    if create_analyzer:
        assert transport.call_args_list[2].kwargs["json"]["models"] == models
    post = transport.call_args_list[-1]
    assert "/analyzers/fsiws_loan_v2:analyze?" in post.args[1]
    assert post.kwargs["json"]["modelDeployments"] == {
        model: "fsiws-cu-selected", "text-embedding-3-large": "fsiws-cu-embedding",
    }


@pytest.mark.parametrize("variable,value", [
    ("FSI_CU_CHAT_DEPLOYMENT", "fsiws-/other"),
    ("FSI_CU_EMBEDDING_DEPLOYMENT", "not-workshop-owned"),
])
def test_cu_deployment_names_fail_before_credentials(monkeypatch, cu_transport, variable, value):
    transport, _, credential = cu_transport
    monkeypatch.setenv(variable, value)
    with pytest.raises(ValueError, match="workshop-prefixed"):
        live.analyze_loan_packet("PUBLIC SYNTHETIC TEST PACKET")
    credential.assert_not_called()
    transport.assert_not_called()


@pytest.fixture
def provisioning_module():
    path = Path(__file__).resolve().parents[2] / "scripts" / "provision_knowledge_iq.py"
    spec = importlib.util.spec_from_file_location("test_provision_knowledge_iq", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("extra", [
    [], ["--cu-chat-version", ""], ["--cu-chat-version", "not/a/version"],
    ["--cu-chat-version", "catalog-version", "--cu-chat-capacity", "0"],
    ["--cu-chat-version", "catalog-version", "--cu-chat-model", "gpt-4.1-mini"],
    ["--cu-chat-version", "catalog-version", "--cu-chat-deployment", "shared-deployment"],
])
def test_provisioning_requires_explicit_valid_model_pin_before_any_action(monkeypatch, provisioning_module, extra):
    module = provisioning_module
    credential = Mock()
    process = Mock()
    monkeypatch.setattr(module, "AzureCliCredential", credential)
    monkeypatch.setattr(module.subprocess, "run", process)
    monkeypatch.setattr(sys, "argv", [
        "provision_knowledge_iq.py", "--subscription", "synthetic-subscription",
        "--tenant", "synthetic-tenant", "--resource-group", "fsiws-test-rg",
        "--search-name", "fsiws-test-search", "--content-name", "fsiws-test-content",
        "--deploy-content-models", *extra,
    ])
    with pytest.raises(SystemExit) as error:
        module.main()
    assert error.value.code == 2
    credential.assert_not_called()
    process.assert_not_called()


@pytest.mark.parametrize("argument", ["--search-name", "--content-name"])
@pytest.mark.parametrize("name", [
    "fsiws-test@evil.example", "fsiws-test/other", "fsiws-test?query=1",
    "fsiws-Uppercase", "fsiws-trailing-", "fsiws--double", "fsiws-",
    "fsiws-" + "a" * 55, "fsiws-test\n",
])
def test_provisioning_rejects_unsafe_service_names_before_credentials(
    monkeypatch, provisioning_module, argument, name,
):
    module = provisioning_module
    credential = Mock()
    process = Mock()
    monkeypatch.setattr(module, "AzureCliCredential", credential)
    monkeypatch.setattr(module.subprocess, "run", process)
    args = [
        "provision_knowledge_iq.py", "--subscription", "synthetic-subscription",
        "--tenant", "synthetic-tenant", "--resource-group", "fsiws-test-rg",
        "--search-name", "fsiws-test-search", "--content-name", "fsiws-test-content",
    ]
    args[args.index(argument) + 1] = name
    monkeypatch.setattr(sys, "argv", args)
    with pytest.raises(SystemExit) as error:
        module.main()
    assert error.value.code == 2
    credential.assert_not_called()
    process.assert_not_called()


@pytest.mark.parametrize("name", ["fsiws-iq-261214", "fsiws-cu-261214", "fsiws-a", "fsiws-" + "a" * 54])
def test_provisioning_accepts_valid_dedicated_service_names(provisioning_module, name):
    assert provisioning_module.workshop_service_name(name) == name

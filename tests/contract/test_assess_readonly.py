"""Exercise the assessment network boundary with synthetic responses only."""

from __future__ import annotations

import ast
import json
from dataclasses import replace
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import pytest

from fsi_workshop import assess

ROOT = Path(__file__).resolve().parents[2]


def target() -> assess.Target:
    return assess.Target(
        "11111111-1111-4111-8111-111111111111", "fsiws-synthetic-rg",
        "fsiws-synthetic-account", "fsiws-synthetic-project",
        search="fsiws-synthetic-search", search_index="synthetic-index",
        vault="fsiws-synthetic-vault", workspace="fsiws-synthetic-workspace",
        workspace_id="22222222-2222-4222-8222-222222222222",
    )


class Response:
    def __init__(self, body: Any = None, status: int = 200) -> None:
        self.status_code = status
        self.body = {} if body is None else body

    def json(self) -> Any:
        if isinstance(self.body, Exception):
            raise self.body
        return self.body


class HTTP:
    def __init__(self, *responses: Response | Exception) -> None:
        self.responses = list(responses)
        self.requests: list[tuple[str, str, dict[str, Any]]] = []
        self.closed = False

    def request(self, method: str, url: str, **kwargs: Any) -> Response:
        self.requests.append((method, url, kwargs))
        assert self.responses, "Unexpected extra API request"
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    def close(self) -> None:
        self.closed = True


def client(*responses: Response | Exception, smoke: bool = False) -> tuple[assess.AuditClient, HTTP]:
    http = HTTP(*responses)
    return assess.AuditClient(target(), smoke=smoke, http=http,
                              token_provider=lambda _: "SYNTHETIC_TOKEN"), http


def test_default_httpx2_transport_is_bounded_authenticated_audited_and_never_follows_redirects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import httpx2

    real_client = httpx2.Client
    constructors: list[dict[str, Any]] = []
    requests: list[httpx2.Request] = []
    created: list[httpx2.Client] = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(302, headers={"Location": "https://evil.invalid/steal"},
                               json={"detail": "Synthetic redirect fixture"})

    def make_client(**kwargs: Any) -> httpx2.Client:
        constructors.append(kwargs.copy())
        transport = httpx2.MockTransport(handle)
        instance = real_client(transport=transport, **kwargs)
        created.append(instance)
        return instance

    monkeypatch.setattr(httpx2, "Client", make_client)
    audit = assess.AuditClient(target(), token_provider=lambda _: "SYNTHETIC_BEARER_TOKEN")
    try:
        outcome = audit.read("account")
        assert constructors == [{"timeout": 20, "follow_redirects": False, "trust_env": False}]
        assert created[0].follow_redirects is False
        assert created[0].trust_env is False
        assert created[0].timeout.read == 20
        assert outcome.status == "ERROR"
        assert len(requests) == 1
        assert requests[0].method == "GET"
        assert str(requests[0].url) == audit.registry["account"].url
        assert requests[0].headers["Authorization"] == "Bearer SYNTHETIC_BEARER_TOKEN"
        calls = [entry for entry in audit.calls if entry["operation"] != "authentication"]
        assert len(calls) == 1
        assert calls[0]["operation"] == "account"
        assert calls[0]["method"] == "GET"
        assert calls[0]["httpStatus"] == 302
        assert "SYNTHETIC_BEARER_TOKEN" not in json.dumps(audit.calls)
    finally:
        audit.close()
    assert created[0].is_closed


def test_default_registry_is_get_or_fixed_aggregate_query_only() -> None:
    registry = assess.operations(target(), "eastus2")
    assert registry
    for name, operation in registry.items():
        assert operation.inference is False, name
        if operation.method == "GET":
            assert operation.payload is None, name
        else:
            assert operation.method == "POST", name
            assert name == "spans"
            assert urlsplit(operation.url).hostname == "api.loganalytics.azure.com"
            assert urlsplit(operation.url).path.endswith("/query")
            assert set(operation.payload or {}) == {"query"}
            assert "summarize" in operation.payload["query"]
        lowered = urlsplit(operation.url).path.lower()
        assert not any(part in lowered for part in ("listkeys", "listsecrets", "/secrets/", "messages", "responses")), name


def test_every_registered_operation_uses_the_audited_boundary() -> None:
    audit, http = client()
    audit.configure_region("eastus2")
    for name, operation in audit.registry.items():
        singletons = {"account", "project", "subscription", "search", "vault", "defender", "index", "spans"}
        http.responses.append(Response({} if name in singletons else {"value": []}))
        outcome = audit.read(name)
        assert outcome.status == "PASS", name
        method, url, kwargs = http.requests[-1]
        assert (method, url) == (operation.method, operation.url)
        assert kwargs["json"] == operation.payload
        assert audit.calls[-1]["operation"] == name
        assert audit.calls[-1]["httpStatus"] == 200
        assert audit.calls[-1]["endpointHash"].startswith("hmac-sha256:")
    assert len(http.requests) == len(audit.registry)
    assert all(request[0] != "POST" or "/query" in request[1] for request in http.requests)


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE", "POST"])
def test_mutating_registered_method_is_rejected_before_authentication(method: str) -> None:
    audit, http = client()
    audit.registry["account"] = replace(audit.registry["account"], method=method)
    with pytest.raises(ValueError, match="allow-list"):
        audit.read("account")
    assert not http.requests
    assert not audit.calls


def test_unregistered_operation_cannot_be_inserted_to_reach_an_arbitrary_host() -> None:
    audit, http = client()
    audit.registry["steal"] = assess.Operation("GET", "https://evil.invalid/steal", assess.ARM_SCOPE, "Reader")
    with pytest.raises(ValueError, match="allow-list"):
        audit.read("steal")
    assert not http.requests


def test_read_only_query_body_is_not_replaceable_by_callers() -> None:
    audit, http = client()
    audit.registry["spans"].payload["query"] = "SYNTHETIC_UNAPPROVED_QUERY"
    with pytest.raises(ValueError, match="allow-list"):
        audit.read("spans")
    assert not http.requests


@pytest.mark.parametrize("next_url", [
    "https://evil.invalid/steal",
    "http://management.azure.com/steal",
    "https://management.azure.com@evil.invalid/steal",
    "https://management.azure.com/other-project?api-version=2025-06-01",
    "/relative/continuation",
])
def test_unsafe_continuations_never_receive_a_second_request(next_url: str) -> None:
    audit, http = client(Response({"value": [], "nextLink": next_url}))
    outcome = audit.read("deployments")
    assert outcome.status == "ERROR"
    assert len(http.requests) == 1


@pytest.mark.parametrize("suffix", [
    "&arbitrary=argument", "&api-version=9999-01-01", "#fragment",
    "&$skiptoken=a&$skiptoken=b",
])
def test_continuation_query_and_fragment_changes_are_rejected(suffix: str) -> None:
    audit, http = client()
    http.responses.append(Response({"value": [], "nextLink": audit.registry["deployments"].url + suffix}))
    assert audit.read("deployments").status == "ERROR"
    assert len(http.requests) == 1


def test_valid_pagination_is_merged_audited_and_cached() -> None:
    audit, http = client()
    next_url = audit.registry["deployments"].url + "&$skiptoken=synthetic"
    http.responses.extend([Response({"value": [{"name": "first"}], "nextLink": next_url}),
                           Response({"value": [{"name": "second"}]})])
    outcome = audit.read("deployments")
    assert outcome.status == "PASS"
    assert outcome.data == [{"name": "first"}, {"name": "second"}]
    assert audit.read("deployments") is outcome
    assert len(http.requests) == 2
    assert len([entry for entry in audit.calls if entry["operation"] == "deployments"]) == 2
    assert len([entry for entry in audit.calls if entry["operation"] == "authentication"]) == 1


def test_repeated_pagination_is_incomplete_evidence() -> None:
    audit, http = client()
    initial = audit.registry["deployments"].url
    http.responses.append(Response({"value": [], "nextLink": initial}))
    assert audit.read("deployments").status == "ERROR"
    assert len(http.requests) == 1


def test_cursor_pagination_cannot_silently_truncate_a_collection() -> None:
    audit, http = client(Response({"data": [{"name": "first"}], "has_more": True}))
    assert audit.read("agents").status == "ERROR"
    assert len(http.requests) == 1


def test_hosted_versions_are_read_through_audited_gets_without_exporting_agent_names() -> None:
    audit, http = client(
        Response({"data": [{"name": "synthetic-private-agent"}], "has_more": False}),
        Response({"data": [{"definition": {"kind": "hosted"},
                            "instance_identity": {"principal_id": "synthetic-principal"}}],
                  "has_more": False}),
    )
    outcome = audit.hosted_versions()
    assert outcome.status == "PASS"
    assert len(outcome.data) == 1
    assert [request[0] for request in http.requests] == ["GET", "GET"]
    assert "/agents/synthetic-private-agent/versions?api-version=v1" in http.requests[1][1]
    assert "synthetic-private-agent" not in json.dumps(audit.calls)


def test_agent_inventory_names_cannot_escape_the_selected_project() -> None:
    audit, http = client(Response({"data": [{"name": "../../other-project"}]}))
    assert audit.hosted_versions().status == "ERROR"
    assert len(http.requests) == 1


@pytest.mark.parametrize("status", [301, 302, 307, 308, 400, 404, 429, 500, 503])
def test_redirects_and_http_errors_are_not_followed_or_retried(status: int) -> None:
    audit, http = client(Response({"message": "SYNTHETIC_PRIVATE_ERROR"}, status))
    outcome = audit.read("account")
    assert outcome.status == "ERROR"
    assert len(http.requests) == 1
    assert "SYNTHETIC_PRIVATE_ERROR" not in json.dumps(audit.calls) + outcome.reason


@pytest.mark.parametrize("status", [401, 403])
def test_permission_denial_is_unavailable_evidence_not_a_pass(status: int) -> None:
    audit, http = client(Response({"message": "SYNTHETIC_PERMISSION_ERROR"}, status))
    assert audit.read("account").status == "MANUAL"
    assert len(http.requests) == 1


@pytest.mark.parametrize("body", [[], "SYNTHETIC_PRIVATE_BODY", ValueError("SYNTHETIC_PRIVATE_JSON_ERROR")])
def test_non_object_or_invalid_json_is_a_private_error(body: Any) -> None:
    audit, http = client(Response(body))
    outcome = audit.read("account")
    assert outcome.status == "ERROR"
    assert "SYNTHETIC_PRIVATE" not in outcome.reason + json.dumps(audit.calls)
    assert len(http.requests) == 1


@pytest.mark.parametrize("bad_collection", [None, {}, "SYNTHETIC_INVALID_COLLECTION", 7])
def test_collection_shape_errors_cannot_be_pass_evidence(bad_collection: Any) -> None:
    audit, _http = client(Response({"value": bad_collection}))
    assert audit.read("deployments").status == "ERROR"


def test_transport_and_authentication_exceptions_are_sanitized() -> None:
    audit, http = client(RuntimeError("SYNTHETIC_TOKEN SYNTHETIC_RESOURCE_ID"))
    outcome = audit.read("account")
    assert outcome.status == "ERROR"
    assert len(http.requests) == 1
    assert "SYNTHETIC_" not in json.dumps(audit.calls) + outcome.reason

    def fail_auth(_scope: str) -> str:
        raise RuntimeError("SYNTHETIC_TOKEN SYNTHETIC_TENANT_ID")

    audit, http = client()
    audit._token_provider = fail_auth
    outcome = audit.read("account")
    assert outcome.status == "MANUAL"
    assert not http.requests
    assert "SYNTHETIC_" not in json.dumps(audit.calls) + outcome.reason


def test_inference_is_separately_opted_in_and_bounded() -> None:
    audit, http = client()
    with pytest.raises(ValueError, match="smoke"):
        audit.run_smoke("synthetic-haiku")
    assert not http.requests

    audit, http = client(Response({"content": [{"text": "SYNTHETIC_RESPONSE"}]}), smoke=True)
    assert audit.run_smoke("synthetic-haiku").status == "PASS"
    assert len(http.requests) == 1
    method, url, kwargs = http.requests[0]
    assert method == "POST"
    assert url.endswith("/anthropic/v1/messages")
    assert kwargs["json"]["max_tokens"] == 16
    assert audit.calls[-1]["inference"] is True
    assert "SYNTHETIC_RESPONSE" not in json.dumps(audit.calls)


def test_network_request_sink_stays_inside_the_audited_read_method() -> None:
    tree = ast.parse((ROOT / "src/fsi_workshop/assess.py").read_text(encoding="utf-8"))
    sinks = []
    for function in ast.walk(tree):
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == "request":
                    sinks.append(function.name)
                assert node.func.attr not in {"post", "put", "patch", "delete", "send"}
    assert sinks == ["read"]

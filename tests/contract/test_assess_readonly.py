"""Exercise the assessment network boundary with synthetic responses only."""

from __future__ import annotations

import ast
import json
from dataclasses import replace
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit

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


def test_cursor_pagination_without_last_id_cannot_silently_truncate_a_collection() -> None:
    audit, http = client(Response({"data": [{"name": "first"}], "has_more": True}))
    assert audit.read("agents").status == "ERROR"
    assert len(http.requests) == 1


def test_agent_cursor_pages_are_merged_audited_and_cached() -> None:
    first = {"id": "synthetic-agent_1", "name": "synthetic-first-agent"}
    second = {"id": "synthetic-agent_2", "name": "synthetic-second-agent"}
    audit, http = client(
        Response({"data": [first], "has_more": True,
                  "first_id": first["id"], "last_id": first["id"]}),
        Response({"data": [second], "has_more": False,
                  "first_id": second["id"], "last_id": second["id"]}),
    )
    initial = audit.registry["agents"].url
    outcome = audit.read("agents")
    assert outcome.status == "PASS"
    assert outcome.data == [first, second]
    assert audit.read("agents") is outcome
    assert [(method, url) for method, url, _ in http.requests] == [
        ("GET", initial), ("GET", initial + "&after=synthetic-agent_1"),
    ]
    calls = [entry for entry in audit.calls if entry["operation"] == "agents"]
    assert len(calls) == 2
    assert all(entry["httpStatus"] == 200 and entry["inference"] is False for entry in calls)
    assert calls[0]["endpointHash"] != calls[1]["endpointHash"]
    assert len([entry for entry in audit.calls if entry["operation"] == "authentication"]) == 1
    assert "synthetic-agent" not in json.dumps(audit.calls)


def test_hosted_version_cursor_pages_preserve_every_runtime_and_cache_the_inventory() -> None:
    first = {"id": "synthetic-version_1", "definition": {"kind": "hosted"},
             "instance_identity": {"principal_id": "synthetic-principal-1"}}
    second = {"id": "synthetic-version_2", "definition": {"kind": "hosted"},
              "instance_identity": {"principal_id": "synthetic-principal-2"}}
    audit, http = client(
        Response({"data": [{"name": "synthetic-private-agent"}], "has_more": False}),
        Response({"data": [first], "has_more": True, "last_id": first["id"]}),
        Response({"data": [second], "has_more": False, "last_id": second["id"]}),
    )
    outcome = audit.hosted_versions()
    assert outcome.status == "PASS"
    assert outcome.data == [first, second]
    assert audit.hosted_versions() is outcome
    assert len(http.requests) == 3
    assert all(request[0] == "GET" for request in http.requests)
    initial = http.requests[1][1]
    assert "/agents/synthetic-private-agent/versions?api-version=v1" in initial
    assert http.requests[2][1] == initial + "&after=synthetic-version_1"
    assert len([entry for entry in audit.calls if entry["operation"] == "agent_versions"]) == 2
    assert "synthetic-private-agent" not in json.dumps(audit.calls)
    assert "synthetic-principal" not in json.dumps(audit.calls)


@pytest.mark.parametrize("use_next_link", [False, True])
def test_version_cursor_accepts_name_and_numeric_version_only(use_next_link: bool) -> None:
    name = "synthetic-private-agent"
    first = {"id": name + ":1", "definition": {"kind": "hosted"}}
    second = {"id": name + ":2", "definition": {"kind": "hosted"}}
    audit, http = client(Response({"data": [{"name": name}], "has_more": False}))
    initial = audit.registry["agents"].url.split("?", 1)[0] + f"/{name}/versions?api-version=v1"
    page: dict[str, Any] = {"data": [first], "has_more": True, "last_id": first["id"]}
    if use_next_link:
        page["nextLink"] = initial + "&after=" + first["id"]
    http.responses.extend([Response(page), Response({"data": [second], "has_more": False})])
    outcome = audit.hosted_versions()
    assert outcome.status == "PASS"
    assert outcome.data == [first, second]
    assert len(http.requests) == 3
    method, continuation, _ = http.requests[2]
    assert method == "GET"
    assert urlsplit(continuation).path == urlsplit(initial).path
    assert dict(parse_qsl(urlsplit(continuation).query)) == {"api-version": "v1", "after": name + ":1"}
    assert "synthetic-private-agent" not in json.dumps(audit.calls)


@pytest.mark.parametrize("cursor", [
    "synthetic-agent:", "synthetic-agent:-1", "synthetic-agent:version", "synthetic-agent:1:2",
    ":1", "synthetic-agent:1/other", "../synthetic-agent:1", "synthetic-agent:1?extra=value",
    "synthetic-agent:1&api-version=other", "synthetic-agent:1#fragment", "x" * 101 + ":1",
])
@pytest.mark.parametrize("use_next_link", [False, True])
def test_invalid_version_cursor_cannot_expand_its_endpoint(cursor: str, use_next_link: bool) -> None:
    name = "synthetic-private-agent"
    audit, http = client(Response({"data": [{"name": name}], "has_more": False}))
    initial = audit.registry["agents"].url.split("?", 1)[0] + f"/{name}/versions?api-version=v1"
    page: dict[str, Any] = {"data": [{"definition": {"kind": "hosted"}}],
                            "has_more": True, "last_id": cursor}
    if use_next_link:
        page["nextLink"] = initial + "&after=" + cursor
    http.responses.append(Response(page))
    outcome = audit.hosted_versions()
    assert outcome.status == "ERROR"
    assert outcome.data is None
    assert len(http.requests) == 2


@pytest.mark.parametrize("cursor", [
    None, "", 7, True, [], {}, "x" * 101, "../other-project", "a.b", "a b",
    "a&api-version=other", "https://evil.invalid/steal", "%2fother", "a\n", "nonascii-\u00e9",
    "synthetic-private-agent:1",
])
def test_invalid_cursor_never_receives_a_second_request(cursor: Any) -> None:
    audit, http = client(Response({"data": [{"name": "first"}],
                                  "has_more": True, "last_id": cursor}))
    outcome = audit.read("agents")
    assert outcome.status == "ERROR"
    assert outcome.data is None
    assert len(http.requests) == 1


@pytest.mark.parametrize("has_more", [None, 1, 0, "true", "false", []])
def test_malformed_cursor_flag_cannot_pass_incomplete_evidence(has_more: Any) -> None:
    audit, http = client(Response({"data": [{"name": "first"}],
                                  "has_more": has_more, "last_id": "synthetic-cursor"}))
    outcome = audit.read("agents")
    assert outcome.status == "ERROR"
    assert outcome.data is None
    assert len(http.requests) == 1


@pytest.mark.parametrize("suffix", [
    "&after=", "&after=first&after=second", "&after=../other", "&after=%2Fother",
    "&after=first&arbitrary=argument", "&after=first&arbitrary=",
    "&after=first&api-version=other", "&after=first#fragment", "&after=first&limit=101",
    "&$skiptoken=synthetic", "&skipToken=synthetic",
])
def test_cursor_next_link_cannot_expand_the_registered_query(suffix: str) -> None:
    audit, http = client()
    http.responses.append(Response({"data": [], "nextLink": audit.registry["agents"].url + suffix}))
    assert audit.read("agents").status == "ERROR"
    assert len(http.requests) == 1


def test_agent_next_link_cannot_use_a_version_cursor() -> None:
    audit, http = client()
    http.responses.append(Response({"data": [], "nextLink": audit.registry["agents"].url
                                    + "&after=synthetic-private-agent:1"}))
    assert audit.read("agents").status == "ERROR"
    assert len(http.requests) == 1


def test_valid_cursor_next_link_stays_on_the_registered_endpoint() -> None:
    audit, http = client()
    next_url = audit.registry["agents"].url + "&after=synthetic-agent_1"
    http.responses.extend([
        Response({"data": [{"name": "first"}], "nextLink": next_url}),
        Response({"data": [{"name": "second"}], "has_more": False}),
    ])
    outcome = audit.read("agents")
    assert outcome.status == "PASS"
    assert outcome.data == [{"name": "first"}, {"name": "second"}]
    assert len(http.requests) == 2
    assert http.requests[1][:2] == ("GET", next_url)


@pytest.mark.parametrize("use_next_link", [False, True])
def test_arm_operations_cannot_gain_cursor_pagination(use_next_link: bool) -> None:
    audit, http = client()
    body: dict[str, Any] = {"value": [{"name": "first"}]}
    if use_next_link:
        body["nextLink"] = audit.registry["deployments"].url + "&after=synthetic-cursor"
    else:
        body.update(has_more=True, last_id="synthetic-cursor")
    http.responses.append(Response(body))
    assert audit.read("deployments").status == "ERROR"
    assert len(http.requests) == 1


def test_repeated_cursor_stops_before_a_third_request() -> None:
    audit, http = client(
        Response({"data": [{"name": "first"}], "has_more": True, "last_id": "same-cursor"}),
        Response({"data": [{"name": "second"}], "has_more": True, "last_id": "same-cursor"}),
    )
    outcome = audit.read("agents")
    assert outcome.status == "ERROR"
    assert "Repeated continuation" in outcome.reason
    assert outcome.data is None
    assert len(http.requests) == 2


@pytest.mark.parametrize(("http_status", "expected"), [(403, "MANUAL"), (500, "ERROR")])
def test_failed_cursor_page_discards_partial_inventory(http_status: int, expected: str) -> None:
    audit, http = client(
        Response({"data": [{"name": "first"}], "has_more": True, "last_id": "first-cursor"}),
        Response({"message": "SYNTHETIC_PRIVATE_ERROR"}, http_status),
    )
    outcome = audit.read("agents")
    assert outcome.status == expected
    assert outcome.data is None
    assert len(http.requests) == 2
    assert audit.read("agents") is outcome
    assert "SYNTHETIC_PRIVATE_ERROR" not in outcome.reason + json.dumps(audit.calls)


def test_cursor_pagination_stops_at_twenty_pages_without_exporting_partial_evidence() -> None:
    audit, http = client(*(Response({
        "data": [{"name": f"synthetic-agent-{page}"}],
        "has_more": True, "last_id": f"synthetic-cursor-{page}",
    }) for page in range(21)))
    outcome = audit.read("agents")
    assert outcome.status == "ERROR"
    assert "Pagination limit" in outcome.reason
    assert outcome.data is None
    assert len(http.requests) == 20
    assert len(http.responses) == 1
    assert len([entry for entry in audit.calls if entry["operation"] == "agents"]) == 20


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


def test_agent_inventory_above_two_hundred_stops_before_any_version_reads() -> None:
    agents = [{"name": f"synthetic-agent-{index}"} for index in range(201)]
    audit, http = client(Response({"data": agents, "has_more": False}))
    outcome = audit.hosted_versions()
    assert outcome.status == "ERROR"
    assert outcome.data is None
    assert "200" in outcome.reason
    assert len(http.requests) == 1
    assert not any(call["operation"] == "agent_versions" for call in audit.calls)


def test_exactly_two_hundred_agents_receive_complete_version_inventory() -> None:
    agents = [{"name": f"synthetic-agent-{index}"} for index in range(200)]
    versions = [{"id": agent["name"] + ":1", "definition": {"kind": "hosted"}} for agent in agents]
    audit, http = client(
        Response({"data": agents, "has_more": False}),
        *(Response({"data": [version], "has_more": False}) for version in versions),
    )
    outcome = audit.hosted_versions()
    assert outcome.status == "PASS"
    assert outcome.data == versions
    assert len(http.requests) == 201
    assert all(method == "GET" for method, _url, _kwargs in http.requests)
    assert len([call for call in audit.calls if call["operation"] == "agent_versions"]) == 200
    assert audit.hosted_versions() is outcome
    assert len(http.requests) == 201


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

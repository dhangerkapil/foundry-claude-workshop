"""Offline tests for the notebook 59 AI Gateway helper (no APIM, no network)."""

from __future__ import annotations

import copy

import pytest
from defusedxml.minidom import parseString

from fsi_workshop import ai_gateway as g


@pytest.fixture(scope="module")
def rows():
    return g.load_estate()


@pytest.fixture(scope="module")
def key():
    return g.load_answer_key()


def test_over_budget_matches_answer_key(rows, key):
    out = g.token_limit_outcomes(rows)
    assert sorted(o["agent_id"] for o in out if o["over_budget"]) == sorted(key["over_budget"])


def test_gateway_throttles_only_gateway_agents(rows, key):
    out = {o["agent_id"]: o["outcome"] for o in g.token_limit_outcomes(rows)}
    assert [a for a, v in sorted(out.items()) if v == "throttled"] == ["AGT-006", "AGT-013"]
    bypass = [a for a, v in sorted(out.items()) if v == "unenforced_bypass"]
    assert bypass == ["AGT-021", "AGT-022"]
    assert set(bypass) <= set(key["governance_gaps"]["bypasses_ai_gateway"])


def test_quota_is_where_spend_reaches_budget(rows):
    for row in rows:
        q = g.agent_quota(row)
        assert (q["tokens"] > q["quota_tokens"]) == q["over_budget"] or q["cost_usd"] == q["budget_usd"]


def test_cost_control_gap_and_chargeback(rows, key):
    assert g.claude_spend_outside_cost_control(rows) == key["cost_control_gap"]
    cb = g.chargeback(rows)
    assert {bu: round(v["gateway_usd"] + v["direct_usd"], 2) for bu, v in cb.items()} == key["cost_by_business_unit"]


@pytest.mark.parametrize("field,value", [("monthly_usd", 0), ("monthly_usd", -5)])
def test_quota_refuses_nonpositive_budget(rows, field, value):
    bad = copy.deepcopy(rows[0])
    bad["budget"][field] = value
    with pytest.raises(ValueError):
        g.agent_quota(bad)


def test_quota_refuses_no_usage(rows):
    bad = copy.deepcopy(rows[0])
    bad["models"] = []
    with pytest.raises(ValueError):
        g.agent_quota(bad)


def test_duplicate_agent_ids_rejected(tmp_path):
    p = tmp_path / "d.jsonl"
    p.write_text('{"agent_id": "A"}\n{"agent_id": "A"}\n', encoding="utf-8")
    with pytest.raises(ValueError):
        g.load_estate(p)


def test_messages_policy_is_wellformed_and_complete():
    xml_text = g.messages_route_policy(agent_quotas={"AGT-001": 1_000_000, "AGT-006": 2_000}, tokens_per_minute=20_000,
                                       dimensions={"BusinessUnit": "meridian-bank"})
    doc = parseString(xml_text)
    limits = doc.getElementsByTagName("llm-token-limit")
    assert len(limits) == 2
    for limit in limits:
        assert limit.getAttribute("counter-key") == '@((string)context.Variables["agent"])'
        assert limit.getAttribute("tokens-per-minute") == "20000"
        assert limit.getAttribute("token-quota-period") == "Monthly"
    assert g.policy_agent_quotas(doc) == {"AGT-001": 1_000_000, "AGT-006": 2_000}
    token = doc.getElementsByTagName("validate-azure-ad-token")[0]
    assert token.getAttribute("output-token-variable-name") == "agent-jwt"
    agent_var = [v for v in doc.getElementsByTagName("set-variable") if v.getAttribute("name") == "agent"][0]
    assert 'GetValueOrDefault("azp"' in agent_var.getAttribute("value")
    otherwise = doc.getElementsByTagName("otherwise")[0]
    assert otherwise.getElementsByTagName("set-status")[0].getAttribute("code") == "403"
    assert doc.getElementsByTagName("authentication-managed-identity")[0].getAttribute("resource") == g.COGNITIVE_SERVICES_AUDIENCE
    dims = [d.getAttribute("name") for d in doc.getElementsByTagName("dimension")]
    assert dims == ["Agent", "API", "Model", "BusinessUnit"]
    assert "api-key" not in xml_text.lower()
    assert "Subscription.Id" not in xml_text


def test_policy_quotas_reproduce_per_agent_outcomes(rows):
    """F123: the generated policy enforces exactly the per-agent quotas the simulation uses."""
    outcomes = g.token_limit_outcomes(rows)
    bank = [o for o in outcomes if o["business_unit"] == "Meridian Bank N.A." and o["gateway"] == "ai_gateway"]
    quotas = g.policy_agent_quotas(parseString(g.messages_route_policy(
        agent_quotas={o["agent_id"]: o["quota_tokens"] for o in bank}, tokens_per_minute=50_000)))
    for o in bank:
        assert (o["tokens"] > quotas[o["agent_id"]]) == (o["outcome"] == "throttled")
    assert [o["agent_id"] for o in bank if o["outcome"] == "throttled"] == ["AGT-006"]


@pytest.mark.parametrize("kwargs", [
    {"agent_quotas": {}, "tokens_per_minute": 10},
    {"agent_quotas": {"A": 0}, "tokens_per_minute": 10},
    {"agent_quotas": {"A": 10}, "tokens_per_minute": 0},
    {"agent_quotas": {"A": 10}, "tokens_per_minute": 10, "quota_period": "Forever"},
    {"agent_quotas": {"A": 10}, "tokens_per_minute": 10, "dimensions": {"A": "1", "B": "2", "C": "3"}},
    {"agent_quotas": {"A": 10}, "tokens_per_minute": 10, "metric_namespace": 'x" injected="1'},
    {"agent_quotas": {'A") || true || ("': 10}, "tokens_per_minute": 10},
    {"agent_quotas": {"A": 10}, "tokens_per_minute": 10, "identity_claim": 'azp", "x'},
])
def test_messages_policy_refuses_unsafe_settings(kwargs):
    with pytest.raises(ValueError):
        g.messages_route_policy(**kwargs)


def _mcp_doc():
    return parseString(g.mcp_allowlist_policy(["get_payment", "list_exceptions"]))


def test_mcp_policy_wellformed_and_refuses_bad_lists():
    doc = _mcp_doc()
    status = doc.getElementsByTagName("inbound")[0].getElementsByTagName("set-status")[0].getAttribute("code")
    for reason, (code, _, _) in g.MCP_DENIALS.items():
        assert f'"{reason}" ? {code}' in status
    for bad in ([], ["ok", "bad name"], ['x");drop']):
        with pytest.raises(ValueError):
            g.mcp_allowlist_policy(bad)


def test_mcp_policy_checks_envelope_before_tool_branch():
    """F124: the generated verdict validates version and method type before passing non-tool methods."""
    doc = _mcp_doc()
    verdict = [v for v in doc.getElementsByTagName("set-variable") if v.getAttribute("name") == "mcp-verdict"][0]
    expr = verdict.getAttribute("value")
    order = [expr.index(s) for s in ('return "malformed_json"', '!= "2.0"', "m.Type != JTokenType.String",
                                     '!= "tools/call") { return "allow"', "n.Type != JTokenType.String",
                                     '? "allow" : "tool_not_allowed"')]
    assert order == sorted(order)
    on_error = doc.getElementsByTagName("on-error")[0]
    assert on_error.getElementsByTagName("set-status")[0].getAttribute("code") == "400"
    assert '"code":-32700' in on_error.getElementsByTagName("set-body")[0].firstChild.data


def test_mcp_policy_separates_parse_errors_from_invalid_requests():
    """F144: the body is read as a JToken, so only unparseable text reaches the -32700 on-error path;
    valid JSON that is not an object is classified as malformed_jsonrpc (-32600) in the verdict."""
    doc = _mcp_doc()
    sets = {v.getAttribute("name"): v.getAttribute("value") for v in doc.getElementsByTagName("set-variable")}
    assert "Body.As<JToken>(preserveContent: true)" in sets["rpc"] and "As<JObject>" not in sets["rpc"]
    expr = sets["mcp-verdict"]
    parse = expr.index('return "malformed_json"')
    not_object = expr.index('if (rpc == null) { return "malformed_jsonrpc"; }')
    assert parse < expr.index("tok as JObject") < not_object < expr.index('!= "2.0"')
    assert g.MCP_DENIALS["malformed_json"][1] == -32700 and g.MCP_DENIALS["malformed_jsonrpc"][1] == -32600


def test_mcp_policy_denial_echoes_request_id():
    """F125: the denial body is built with the request's id (null only when it has none)."""
    body = _mcp_doc().getElementsByTagName("inbound")[0].getElementsByTagName("set-body")[0].firstChild.data
    assert 'new JProperty("id", rid)' in body
    assert 'rpc["id"]' in body and "JValue.CreateNull()" in body


@pytest.mark.parametrize("body,expected", [
    ({"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "get_payment"}}, ("allow", "allow_listed")),
    ({"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "release_payment"}}, ("deny", "tool_not_allowed")),
    ({"jsonrpc": "2.0", "method": "tools/list"}, ("allow", "not_a_tool_call")),
    ({"jsonrpc": "2.0", "method": "tools/call", "params": {}}, ("deny", "missing_tool_name")),
    ({"jsonrpc": "2.0", "method": "tools/call", "params": "get_payment"}, ("deny", "missing_tool_name")),
    ({"jsonrpc": "1.0", "method": "tools/call"}, ("deny", "malformed_jsonrpc")),
    ({"jsonrpc": "1.0", "method": "tools/call", "params": {"name": "get_payment"}}, ("deny", "malformed_jsonrpc")),
    ({"jsonrpc": "2.0", "method": 7}, ("deny", "malformed_jsonrpc")),
    ({}, ("deny", "malformed_jsonrpc")),
    ("not json", ("deny", "malformed_json")),
    ('{"jsonrpc": "2.0", "method"', ("deny", "malformed_json")),
    (b"", ("deny", "malformed_json")),
    (None, ("deny", "malformed_json")),
    # F144: valid JSON that is not a request object is an invalid request (-32600), not a parse error.
    ("[]", ("deny", "malformed_jsonrpc")),
    ("[1]", ("deny", "malformed_jsonrpc")),
    ("null", ("deny", "malformed_jsonrpc")),
    ('"tools/call"', ("deny", "malformed_jsonrpc")),
    ([], ("deny", "malformed_jsonrpc")),
    ('{"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "get_payment"}}', ("allow", "allow_listed")),
])
def test_mcp_decision_fails_closed(body, expected):
    assert g.mcp_decision(body, ["get_payment", "list_exceptions"]) == expected


@pytest.mark.parametrize("body,reason,status,rid", [
    ({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "release_payment"}}, "tool_not_allowed", 403, 4),
    ({"jsonrpc": "2.0", "id": "a-1", "method": "tools/call"}, "missing_tool_name", 400, "a-1"),
    ({"jsonrpc": "1.0", "id": True, "method": "tools/call"}, "malformed_jsonrpc", 400, None),
    ({}, "malformed_jsonrpc", 400, None),
    (None, "malformed_json", 400, None),
    ("[]", "malformed_jsonrpc", 400, None),
    ('{"jsonrpc": "2.0", "id": 9, "method": 1}', "malformed_jsonrpc", 400, 9),
])
def test_mcp_denial_is_a_valid_jsonrpc_error(body, reason, status, rid):
    types = pytest.importorskip("mcp.types")
    got_status, err = g.mcp_denial(body, reason)
    assert got_status == status and err["id"] == rid
    assert err["error"]["code"] == g.MCP_DENIALS[reason][1]
    types.JSONRPCError.model_validate(err)


def test_metric_record_from_usage():
    class U:
        input_tokens, output_tokens = 120, 30
    rec = g.metric_record(U(), model="claude-haiku-5-5", business_unit="Meridian Bank N.A.")
    assert rec["total_tokens"] == 150 and rec["dimensions"]["Model"] == "claude-haiku-5-5"

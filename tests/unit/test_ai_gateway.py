"""Offline tests for the notebook 59 AI Gateway helper (no APIM, no network)."""

from __future__ import annotations

import copy
import xml.dom.minidom

import pytest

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
    xml_text = g.messages_route_policy(quota_tokens=1_000_000, tokens_per_minute=20_000,
                                       dimensions={"BusinessUnit": "meridian-bank"})
    doc = xml.dom.minidom.parseString(xml_text)
    limit = doc.getElementsByTagName("llm-token-limit")[0]
    assert limit.getAttribute("token-quota") == "1000000"
    assert limit.getAttribute("tokens-per-minute") == "20000"
    assert limit.getAttribute("token-quota-period") == "Monthly"
    assert doc.getElementsByTagName("authentication-managed-identity")[0].getAttribute("resource") == g.COGNITIVE_SERVICES_AUDIENCE
    dims = [d.getAttribute("name") for d in doc.getElementsByTagName("dimension")]
    assert dims == ["Subscription", "API", "Model", "BusinessUnit"]
    assert "api-key" not in xml_text.lower()


@pytest.mark.parametrize("kwargs", [
    {"quota_tokens": 0, "tokens_per_minute": 10},
    {"quota_tokens": 10, "tokens_per_minute": 0},
    {"quota_tokens": 10, "tokens_per_minute": 10, "quota_period": "Forever"},
    {"quota_tokens": 10, "tokens_per_minute": 10, "dimensions": {"A": "1", "B": "2", "C": "3"}},
    {"quota_tokens": 10, "tokens_per_minute": 10, "metric_namespace": 'x" injected="1'},
])
def test_messages_policy_refuses_unsafe_settings(kwargs):
    with pytest.raises(ValueError):
        g.messages_route_policy(**kwargs)


def test_mcp_policy_wellformed_and_refuses_bad_lists():
    doc = xml.dom.minidom.parseString(g.mcp_allowlist_policy(["get_payment", "list_exceptions"]))
    assert doc.getElementsByTagName("set-status")[0].getAttribute("code") == "403"
    for bad in ([], ["ok", "bad name"], ['x");drop']):
        with pytest.raises(ValueError):
            g.mcp_allowlist_policy(bad)


@pytest.mark.parametrize("body,expected", [
    ({"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "get_payment"}}, ("allow", "allow_listed")),
    ({"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "release_payment"}}, ("deny", "tool_not_allowed")),
    ({"jsonrpc": "2.0", "method": "tools/list"}, ("allow", "not_a_tool_call")),
    ({"jsonrpc": "2.0", "method": "tools/call", "params": {}}, ("deny", "missing_tool_name")),
    ({"jsonrpc": "2.0", "method": "tools/call", "params": "get_payment"}, ("deny", "missing_tool_name")),
    ({"jsonrpc": "1.0", "method": "tools/call"}, ("deny", "malformed_jsonrpc")),
    ("not json", ("deny", "malformed_jsonrpc")),
    (None, ("deny", "malformed_jsonrpc")),
])
def test_mcp_decision_fails_closed(body, expected):
    assert g.mcp_decision(body, ["get_payment", "list_exceptions"]) == expected


def test_metric_record_from_usage():
    class U:
        input_tokens, output_tokens = 120, 30
    rec = g.metric_record(U(), model="claude-haiku-5-5", business_unit="Meridian Bank N.A.")
    assert rec["total_tokens"] == 150 and rec["dimensions"]["Model"] == "claude-haiku-5-5"

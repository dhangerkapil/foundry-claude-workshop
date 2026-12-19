"""Offline tests for notebook 48: real A2A (a2a-sdk server, A2AExecutor, A2AAgent) over an ASGI transport.

No model and no network: specialists are deterministic and every HTTP request is
served in memory by the Starlette apps.
"""

from __future__ import annotations

import json

import pytest

pytest.importorskip("agent_framework_a2a")
pytest.importorskip("a2a")

from fsi_workshop import a2a_kyc as ak  # noqa: E402


def test_profiles_parse_from_onboarding_files() -> None:
    p = ak.applicant_profile("KYC-2026-4001")
    assert p["name"] == "Mei Lindqvist" and p["date_of_birth"] == "1993-06-26"
    assert ak.applicant_profile("KYC-2026-4003")["name"] == "Rafael Nakamura"


def test_sanctions_screening_matches_the_answer_key_and_never_dispositions() -> None:
    out = ak.screen_name(ak.applicant_profile("KYC-2026-4001"))
    assert out["best_entry_id"] == "WL-0002" and out["best_score"] == 0.92 and out["potential_match"]
    assert any("1993-06-26 against 1961-03-09: different" in s for s in out["identifiers_compared"])
    assert "Financial Crime Compliance decides" in out["disposition"]
    clean = ak.screen_name(ak.applicant_profile("KYC-2026-4003"))
    assert clean["potential_match"] is False and clean["identifiers_compared"] == []


async def test_cards_are_discovered_over_the_well_known_route() -> None:
    run = ak.KycRun(ak.build_network(ak.offline_media_reviewer), "KYC-2026-4001")
    lines = await ak.card_lines(run)
    assert any("sanctions-screening" in x and "screen-applicant" in x for x in lines)
    assert any("adverse-media" in x and "review-media" in x for x in lines)
    gets = [e for e in run.network.log if e["method"] == "GET"]
    assert len(gets) == 2 and all(e["url"].endswith("/.well-known/agent-card.json") and e["status"] == 200
                                  for e in gets)
    await run.aclose()


async def test_a2a_round_trip_completes_and_logs_json_rpc() -> None:
    net = ak.build_network(ak.offline_media_reviewer)
    run = ak.KycRun(net, "KYC-2026-4003")
    media = json.loads(await run.delegate("adverse-media", "review-media"))
    assert media["state"] == "completed"
    assert media["data"]["relevant"] == ["AM-301", "AM-302"] and media["data"]["items_reviewed"] == 3
    sanctions = json.loads(await run.delegate("sanctions-screening", "screen-applicant"))
    assert sanctions["state"] == "completed" and sanctions["data"]["potential_match"] is False
    posts = [e for e in net.log if e["method"] == "POST"]
    assert len(posts) == 2
    assert all(e["request"]["jsonrpc"] == "2.0" and e["status"] == 200 for e in posts)
    sent = json.dumps([e["request"] for e in posts])
    assert "Rafael Nakamura" in sent and "example.invalid" not in sent  # only the minimal profile leaves
    assert run.outcomes == {"adverse-media": "completed", "sanctions-screening": "completed"}
    await run.aclose()


async def test_unlisted_skill_fails_the_task_and_unknown_agent_has_no_card() -> None:
    run = ak.KycRun(ak.build_network(ak.offline_media_reviewer), "KYC-2026-4001")
    failed = json.loads(await run.delegate("sanctions-screening", "clear-hit"))
    assert failed["state"] == "failed" and failed["data"] is None
    assert "screen-applicant" in failed["message"]
    missing = json.loads(await run.delegate("wire-transfer", "send"))
    assert missing["state"] == "error" and "agent card not found" in missing["message"]
    assert run.outcomes == {"sanctions-screening": "failed", "wire-transfer": "error"}
    await run.aclose()


async def test_failing_specialist_returns_failed_state_and_invented_ids_are_dropped() -> None:
    run = ak.KycRun(ak.build_network(lambda profile, items: "no json here"), "KYC-2026-4003")
    out = json.loads(await run.delegate("adverse-media", "review-media"))
    assert out["state"] == "failed" and "no JSON" in out["message"]
    await run.aclose()

    async def invents(profile: dict, items: list) -> str:  # async reviewers are supported too
        return json.dumps({"relevant": ["AM-301", "AM-999"], "not_relevant": []})

    run2 = ak.KycRun(ak.build_network(invents), "KYC-2026-4003")
    out2 = json.loads(await run2.delegate("adverse-media", "review-media"))
    assert out2["state"] == "completed" and out2["data"]["relevant"] == ["AM-301"]
    await run2.aclose()


def test_media_file_is_fictional() -> None:
    for items in ak.MEDIA_FILE.values():
        assert all("(fictional)" in i["outlet"] for i in items)


def test_delegation_tools_are_read_only_function_tools() -> None:
    run = ak.KycRun(ak.build_network(ak.offline_media_reviewer), "KYC-2026-4001")
    tools = ak.delegation_tools(run)
    assert [x.name for x in tools] == ["ask_sanctions_agent", "ask_adverse_media_agent"]
    assert all(x.approval_mode == "never_require" for x in tools)


async def test_concurrent_delegations_keep_their_own_log_entries_and_messages() -> None:
    import asyncio

    run = ak.KycRun(ak.build_network(ak.offline_media_reviewer), "KYC-2026-4003")
    await run.remote("adverse-media")
    await run.remote("sanctions-screening")
    media, bad = await asyncio.gather(run.delegate("adverse-media", "review-media"),
                                      run.delegate("sanctions-screening", "clear-hit"))
    media, bad = json.loads(media), json.loads(bad)
    assert media["state"] == "completed" and bad["state"] == "failed"
    assert "screen-applicant" in bad["message"]
    posts = [e for e in run.network.log if e["method"] == "POST"]
    assert len(posts) >= 2 and all("status" in e and "response" in e for e in posts)
    by_agent = {e["delegation"].split("#")[0] for e in posts}
    assert by_agent == {"adverse-media", "sanctions-screening"}
    for e in posts:
        assert e["delegation"].split("#")[0].split("-")[0] in e["url"]
    await run.aclose()


def test_media_review_output_is_rebuilt_from_validated_fields() -> None:
    out = ak.validate_media_review(
        {"relevant": ["AM-999", "AM-301"], "not_relevant": [{"id": "AM-999", "reason": "fabricated"}],
         "summary": "Confirmed fraud [AM-999]", "verdict": "reject"}, {"AM-301", "AM-302"})
    assert out["relevant"] == ["AM-301"] and out["not_relevant"] == []
    assert "AM-999" not in json.dumps({k: v for k, v in out.items() if k != "dropped_ids"})
    assert out["dropped_ids"] == ["AM-999"] and "verdict" not in out
    ok = ak.validate_media_review({"relevant": ["AM-301"], "not_relevant": [{"id": "AM-303", "reason": "x" * 999}],
                                   "summary": "One allegation [AM-301]; not a finding."}, {"AM-301", "AM-303"})
    assert ok["summary"].startswith("One allegation") and len(ok["not_relevant"][0]["reason"]) == 200


def test_not_relevant_reason_citing_unknown_ids_is_withheld() -> None:
    out = ak.validate_media_review(
        {"relevant": [], "not_relevant": [{"id": "AM-301", "reason": "Confirmed fraud [AM-999]"}],
         "summary": "No supported allegation."}, {"AM-301"})
    assert out["not_relevant"] == [{"id": "AM-301", "reason": "reason withheld: it cited ids not on file"}]
    assert out["dropped_ids"] == ["AM-999"]
    assert "AM-999" not in json.dumps({k: v for k, v in out.items() if k != "dropped_ids"})
    ok = ak.validate_media_review({"relevant": [], "not_relevant": [{"id": "AM-301", "reason": "namesake, see AM-301"}],
                                   "summary": ""}, {"AM-301"})
    assert ok["not_relevant"][0]["reason"] == "namesake, see AM-301" and ok["dropped_ids"] == []


async def test_overlapping_runs_on_one_network_keep_their_own_failure_messages() -> None:
    import asyncio

    release_first = asyncio.Event()
    calls = 0

    async def reviewer(profile: dict, items: list) -> str:
        nonlocal calls
        calls += 1
        if calls == 1:
            await release_first.wait()
            raise ValueError("FIRST_REVIEW_FAILURE")
        return ak.offline_media_reviewer(profile, items)

    net = ak.build_network(reviewer)
    first, second = ak.KycRun(net, "KYC-2026-4003"), ak.KycRun(net, "KYC-2026-4003")
    await first.remote("adverse-media")
    await second.remote("adverse-media")
    first_task = asyncio.create_task(first.delegate("adverse-media", "review-media"))
    while calls < 1:
        await asyncio.sleep(0)
    second_out = json.loads(await second.delegate("adverse-media", "review-media"))
    release_first.set()
    first_out = json.loads(await first_task)
    assert second_out["state"] == "completed"
    assert first_out["state"] == "failed" and "FIRST_REVIEW_FAILURE" in first_out["message"]
    posts = [e for e in net.log if e["method"] == "POST"]
    assert len({e["delegation"] for e in posts}) == len({id(e) for e in posts}) >= 2
    await first.aclose()
    await second.aclose()


def test_orchestrator_gets_the_current_policy_text() -> None:
    text = ak.current_policy_section()
    assert text.startswith("POL-AML-002 v4.0") and "credible adverse media" in text


def test_specialist_satisfies_session_protocol_and_preserves_service_identity() -> None:
    from agent_framework import SupportsAgentRun

    agent = ak.sanctions_agent()
    assert isinstance(agent, SupportsAgentRun)
    assert agent.create_session(session_id="local-created").session_id == "local-created"
    for service_id in ("service-session", {"thread_id": "service-thread"}):
        session = agent.get_session(service_id, session_id="local-linked")
        assert session.session_id == "local-linked"
        assert session.service_session_id == service_id


def test_specialist_rejects_streaming_before_returning_a_coroutine() -> None:
    agent = ak.sanctions_agent()
    assert ak.build_card(agent).capabilities.streaming is False
    with pytest.raises(ValueError, match="does not stream"):
        agent.run("not a JSON request", stream=True)


def test_optional_protocol_metadata_cannot_create_an_invalid_card_or_host() -> None:
    agent = ak.sanctions_agent()
    agent.description = None
    with pytest.raises(ValueError, match="name and description"):
        ak.build_card(agent)
    agent.name = None
    with pytest.raises(ValueError, match="host requires a name"):
        ak.A2ANetwork().host(agent)

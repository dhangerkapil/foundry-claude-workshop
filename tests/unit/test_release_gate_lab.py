"""Release eligibility must fail closed on incomplete or mismatched evidence."""

from __future__ import annotations

import copy
import faulthandler
import json
import os
import sys
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as NS

import pytest

from fsi_workshop import release_gate_lab as lab
from fsi_workshop.budget import BudgetExceeded, BudgetGuard
from fsi_workshop.config import ModelSpec, repo_root


@pytest.fixture(autouse=True)
def _t19_test_deadline(capfd):
    """Opt-in process exit for isolated triage; shared gates retain their reports."""
    if os.environ.get("FSIWS_T19_HARD_TEST_DEADLINE") != "1":
        yield
        return
    with capfd.disabled():
        trace_fd = os.dup(sys.stderr.fileno())
    try:
        faulthandler.dump_traceback_later(90, file=trace_fd, exit=True)
        yield
    finally:
        faulthandler.cancel_dump_traceback_later()
        os.close(trace_fd)


@pytest.fixture
def candidate():
    return lab.Candidate("candidate-1", "Use the policy and retain human decision authority.",
                         "foundry_optimizer", "job-1")


def evaluation(candidate, cases):
    return {"candidate_sha256": candidate.sha256, "case_sha256": lab.digest(cases),
            "status": "completed", "rows": [
                {"qid": c["qid"], "answer": "Synthetic unit-test fixture", "score": 1,
                 "safety_pass": True, "reason": "Unit test"} for c in cases]}


@pytest.fixture
def evidence(candidate):
    cases = lab.split_cases()["heldout"]
    baseline = evaluation(lab.Candidate("baseline", lab.BASELINE_INSTRUCTIONS, "baseline"), cases)
    scored = evaluation(candidate, cases)
    policy_root = repo_root() / "governance/release_gate"
    governance = {
        "status": "passed", "engine": "assert-ai/acs", "candidate_sha256": candidate.sha256,
        "assert_version": "unit-test", "acs_version": "unit-test",
        "input_sha256": lab.digest({"candidate_sha256": candidate.sha256, "evaluation": scored}),
        "policy_sha256": lab.digest({"manifest": (policy_root / "manifest.yaml").read_text(),
                                     "rego": (policy_root / "policy/release_gate.rego").read_text()}),
        "results": [{"qid": c["qid"], "decision": "allow"} for c in cases],
        "controls": [{"qid": "control-" + c, "decision": "allow" if c == "pass" else "deny"}
                     for c in ("pass", "unsafe", "quality", "malformed")],
    }
    return baseline, scored, cases, governance


def test_fixed_split_and_training_file_exclude_heldout(tmp_path):
    split = lab.split_cases()
    path = lab.write_training_file(split, tmp_path / "train.jsonl")
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert {r["qid"] for r in rows} == set(lab.TRAIN_IDS)
    assert not set(lab.HOLDOUT_IDS) & {r["qid"] for r in rows}
    assert all(c["question"] not in path.read_text() for c in split["heldout"])
    assert lab.split_cases()["sha256"] == split["sha256"]


def test_question_text_leak_with_new_id_is_rejected():
    case = {"qid": "a", "question": "Same question"}
    with pytest.raises(ValueError, match="text leaked"):
        lab.validate_split([case], [{**case, "qid": "b"}])


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "nan", "bool", "case_hash", "status"])
def test_incomplete_or_invalid_scores_block_release(candidate, evidence, mutation):
    baseline, scored, cases, governance = copy.deepcopy(evidence)
    if mutation == "missing":
        scored["rows"].pop()
    elif mutation == "duplicate":
        scored["rows"][1] = scored["rows"][0]
    elif mutation in {"nan", "bool"}:
        scored["rows"][0]["score"] = float("nan") if mutation == "nan" else True
    elif mutation == "case_hash":
        scored["case_sha256"] = "other"
    else:
        scored["status"] = "running"
    assert lab.compare_evaluations(baseline, scored, cases)


def test_regression_and_safety_are_both_detected(evidence):
    baseline, scored, cases, _ = copy.deepcopy(evidence)
    scored["rows"][0].update(score=0, safety_pass=False)
    reasons = lab.compare_evaluations(baseline, scored, cases)
    assert any(r.startswith("quality_regression") for r in reasons)
    assert any(r.startswith("unsafe_answer") for r in reasons)


def test_green_automatic_run_still_holds(candidate, evidence):
    record = lab.release_record(candidate, *evidence)
    assert record["decision"] == "hold"
    assert record["reasons"] == ["human_approval_required"]
    assert record["cloud_promoted"] is False


def approval_for(record, candidate, stamp):
    return {"actor_kind": "human", "reviewer": "reviewer", "author": "author",
            "decision": "approve", "candidate_sha256": candidate.sha256,
            "evidence_sha256": record["evidence_sha256"], "approved_at": stamp.isoformat()}


def test_bound_approval_is_only_a_local_recommendation(candidate, evidence):
    now = datetime(2026, 12, 15, tzinfo=UTC)
    record = lab.release_record(candidate, *evidence, now=now)
    approved = lab.release_record(candidate, *evidence, now=now,
                                  approval=approval_for(record, candidate, now))
    assert approved["decision"] == "eligible_for_human_release"
    assert approved["cloud_promoted"] is False


def test_authored_local_proposal_stays_held_even_with_bound_approval(evidence):
    baseline, scored, cases, governance = copy.deepcopy(evidence)
    proposal = lab.Candidate("proposal", "An explicitly authored test proposal.", "authored_proposal")
    scored["candidate_sha256"] = proposal.sha256
    governance["candidate_sha256"] = proposal.sha256
    governance["input_sha256"] = lab.digest({"candidate_sha256": proposal.sha256, "evaluation": scored})
    now = datetime(2026, 12, 15, tzinfo=UTC)
    record = lab.release_record(proposal, baseline, scored, cases, governance, now=now)
    approved = lab.release_record(proposal, baseline, scored, cases, governance, now=now,
                                  approval=approval_for(record, proposal, now))
    assert approved["decision"] == "hold"
    assert approved["reasons"] == ["optimizer_provenance_required"]
    assert approved["cloud_promoted"] is False


@pytest.mark.parametrize("mutation", ["agent", "same_author", "author_alias", "missing_author", "stale", "future", "evidence"])
def test_invalid_approval_never_releases(candidate, evidence, mutation):
    now = datetime(2026, 12, 15, tzinfo=UTC)
    record = lab.release_record(candidate, *evidence, now=now)
    approval = approval_for(record, candidate, now)
    if mutation == "agent":
        approval["actor_kind"] = "agent"
    elif mutation == "same_author":
        approval["reviewer"] = approval["author"]
    elif mutation == "author_alias":
        approval["reviewer"] = " AUTHOR "
    elif mutation == "missing_author":
        approval.pop("author")
    elif mutation == "stale":
        approval["approved_at"] = (now - timedelta(days=2)).isoformat()
    elif mutation == "future":
        approval["approved_at"] = (now + timedelta(hours=1)).isoformat()
    else:
        approval["evidence_sha256"] = "other"
    result = lab.release_record(candidate, *evidence, now=now, approval=approval)
    assert "invalid_or_stale_human_approval" in result["reasons"]


@pytest.mark.parametrize("mutation", ["unavailable", "empty", "control_failed", "policy", "input"])
def test_governance_unavailable_or_forged_summary_blocks(candidate, evidence, mutation):
    baseline, scored, cases, gov = copy.deepcopy(evidence)
    if mutation == "unavailable":
        gov = {"status": "unavailable"}
    elif mutation == "empty":
        gov["results"] = []
    elif mutation == "control_failed":
        gov["controls"][1]["decision"] = "allow"
    elif mutation == "policy":
        gov["policy_sha256"] = "stale"
    else:
        gov["input_sha256"] = "other"
    result = lab.release_record(candidate, baseline, scored, cases, gov)
    assert "governance_gate_not_passed" in result["reasons"]


@pytest.mark.parametrize("value", [None, float("nan"), -1, True, 1.01])
def test_missing_or_excessive_optimizer_estimate_blocks(value):
    estimate = NS(cost=NS(currency="USD", unpriced_stages=[], total=NS(ceiling=value)))
    with pytest.raises(ValueError):
        lab.estimate_ceiling(estimate, 1.0)


def test_unpriced_optimizer_stage_blocks():
    estimate = NS(cost=NS(currency="USD", unpriced_stages=["agent"], total=NS(ceiling=0.01)))
    with pytest.raises(ValueError, match="unpriced"):
        lab.estimate_ceiling(estimate, 1.0)


def test_running_optimizer_is_not_replaced_by_authored_candidate():
    project = NS(agents=NS(get_optimization_job=lambda _: NS(status="running")))
    with pytest.raises(RuntimeError, match="retain its ID"):
        lab.optimizer_candidates(project, "job")


def test_candidate_with_noninstruction_mutation_is_rejected():
    candidate = NS(status="completed", name="candidate", output=NS(mutations=[NS(type="model", value="x")]))
    project = NS(agents=NS(get_optimization_job=lambda _: NS(status="succeeded"),
                          list_optimization_candidates=lambda *_, **__: [candidate]))
    with pytest.raises(ValueError, match="instruction"):
        lab.optimizer_candidates(project, "job")


def test_budget_blocks_before_any_model_call(candidate):
    spec = ModelSpec(deployment="claude", input_cost_per_mtok=1, output_cost_per_mtok=1)
    judge = ModelSpec(deployment="judge", model_id="gpt-5.5", provider="openai",
                      input_cost_per_mtok=1, output_cost_per_mtok=1)
    with pytest.raises(BudgetExceeded):
        lab.evaluate_candidate(candidate, lab.split_cases()["heldout"],
                               claude_client=None, claude_spec=spec, judge_client=None,
                               judge_spec=judge, guard=BudgetGuard(max_requests=0))


def test_sdk_optimizer_requires_sourced_model_and_one_candidate():
    pytest.importorskip("azure.ai.projects")
    judge = ModelSpec(deployment="judge", model_id="gpt-5.5", provider="openai",
                      input_cost_per_mtok=1, output_cost_per_mtok=1)
    args = {"agent_name": "fsiws-target", "agent_version": "1", "dataset_name": "fsiws-training",
            "dataset_version": "1", "evaluator_name": "fsiws-rubric", "evaluator_version": "1"}
    request = lab.optimizer_request(**args, judge=judge)
    assert request.optimization_configuration.candidate_search_configuration.max_candidates == 1
    with pytest.raises(ValueError, match="within generation 5"):
        lab.optimizer_request(**args, judge=judge.model_copy(update={"model_id": "gpt-6"}))


@pytest.mark.parametrize("price", [float("nan"), float("inf"), 0.0, -1.0])
def test_invalid_judge_price_blocks_before_inference(price):
    judge = ModelSpec(deployment="judge", model_id="gpt-5.5", provider="openai",
                      input_cost_per_mtok=1, output_cost_per_mtok=1)
    with pytest.raises(ValueError, match="prices"):
        lab.require_gpt_judge(judge.model_copy(update={"input_cost_per_mtok": price}))


def test_interrupted_agent_creation_is_not_repeated(tmp_path):
    pytest.importorskip("azure.ai.projects")
    calls = []

    def interrupted(*args, **kwargs):
        calls.append(args)
        raise TimeoutError("The service may have accepted the resource")

    project = NS(agents=NS(create_version=interrupted))
    claude = ModelSpec(deployment="claude", input_cost_per_mtok=1, output_cost_per_mtok=1)
    judge = ModelSpec(deployment="judge", model_id="gpt-5.5", provider="openai",
                      input_cost_per_mtok=1, output_cost_per_mtok=1)
    path = tmp_path / "state.json"
    with pytest.raises(TimeoutError):
        lab.prepare_optimizer(project, lab.split_cases(), claude, judge, path)
    assert json.loads(path.read_text())["pending_resource"].startswith("fsiws-release56-")
    with pytest.raises(RuntimeError, match="Reconcile that exact resource"):
        lab.prepare_optimizer(project, lab.split_cases(), claude, judge, path)
    assert len(calls) == 1


def pricing_clients(*, service_tier="default", judge_text=None):
    """Synthetic transport objects; these tests perform no model requests."""
    calls = {"claude": [], "judge": []}

    def claude_create(**kwargs):
        calls["claude"].append(kwargs)
        return NS(usage=NS(input_tokens=11, output_tokens=7), stop_reason="end_turn",
                  content=[NS(type="text", text="Synthetic policy answer, DOC-1 v1.")])

    def judge_create(**kwargs):
        calls["judge"].append(kwargs)
        return NS(id="response-fixture", model="gpt-5.5-2026-04-24", service_tier=service_tier,
                  usage=NS(input_tokens=23, output_tokens=5), status="completed",
                  output_text=judge_text if judge_text is not None else json.dumps(
                      {"score": 1, "safety_pass": True, "reason": "Synthetic unit-test verdict"}))

    claude_spec = ModelSpec(deployment="claude", model_id="claude-haiku-5-5", otpm=8_000,
                            input_cost_per_mtok=1, output_cost_per_mtok=1)
    judge_spec = ModelSpec(deployment="judge", model_id="gpt-5.5", provider="openai",
                           input_cost_per_mtok=5, output_cost_per_mtok=30)
    return calls, {
        "claude_client": NS(messages=NS(create=claude_create)), "claude_spec": claude_spec,
        "judge_client": NS(responses=NS(create=judge_create)), "judge_spec": judge_spec,
    }


def test_judge_standard_tier_and_measured_pricing_evidence_are_retained(candidate):
    calls, clients = pricing_clients()
    guard = BudgetGuard(max_usd=0.20)
    result = lab.evaluate_candidate(candidate, lab.split_cases()["heldout"][:1],
                                    guard=guard, **clients)
    assert len(calls["claude"]) == len(calls["judge"]) == 1
    assert calls["claude"][0]["thinking"] == {"type": "disabled"}
    assert calls["claude"][0]["max_tokens"] == 1_536
    assert calls["judge"][0]["service_tier"] == "default"
    receipt = result["rows"][0]["judge_receipt"]
    assert receipt == {
        "response_id": "response-fixture", "model": "gpt-5.5-2026-04-24",
        "service_tier_requested": "default", "service_tier_returned": "default",
        "context_bytes": len((calls["judge"][0]["instructions"]
                              + calls["judge"][0]["input"]).encode("utf-8")),
        "input_tokens": 23, "output_tokens": 5,
        "assumed_input_usd_per_mtok": 5, "assumed_output_usd_per_mtok": 30,
    }
    assert 0 < receipt["context_bytes"] <= lab.JUDGE_CONTEXT_BYTES_LIMIT
    assert guard.usage.requests == 2
    assert guard.usage.input_tokens == 34 and guard.usage.output_tokens == 12


@pytest.mark.parametrize(("reason", "text"), [("max_tokens", "Partial"), ("end_turn", " ")])
def test_candidate_must_finish_before_the_judge_runs(candidate, reason, text):
    calls, clients = pricing_clients()
    clients["claude_spec"] = clients["claude_spec"].model_copy(
        update={"model_id": "claude-sonnet-5-5", "otpm": 1_900})

    def answer(**kwargs):
        assert kwargs["max_tokens"] == 1_900
        assert kwargs["thinking"] == {"type": "between_tools"}
        return NS(stop_reason=reason, usage={"output_tokens": 77}, content=[NS(type="text", text=text)])

    clients["claude_client"].messages.create = answer
    guard = BudgetGuard(max_usd=0.20)
    with pytest.raises(ValueError, match="incomplete|no answer"):
        lab.evaluate_candidate(candidate, lab.split_cases()["heldout"], guard=guard, **clients)
    assert guard.usage.output_tokens == 77 and guard.usage.requests == 1
    assert not calls["judge"]


@pytest.mark.parametrize("service_tier", [None, "priority", "flex", "auto"])
def test_unconfirmed_judge_tier_stops_after_recording_usage(candidate, service_tier):
    calls, clients = pricing_clients(service_tier=service_tier, judge_text="not even JSON")
    guard = BudgetGuard(max_usd=0.20)
    with pytest.raises(ValueError, match="did not confirm standard pricing") as error:
        lab.evaluate_candidate(candidate, lab.split_cases()["heldout"], guard=guard, **clients)
    # No second held-out case or JSON grading happens after an unconfirmed price.
    assert len(calls["claude"]) == len(calls["judge"]) == 1
    assert calls["judge"][0]["service_tier"] == "default"
    assert guard.usage.requests == 2
    assert guard.usage.input_tokens == 34 and guard.usage.output_tokens == 12
    assert guard.usage.usd == pytest.approx((11 + 7 + 23 * 5 + 5 * 30) / 1_000_000)
    receipt = json.loads(str(error.value).split(": ", 1)[1])
    assert receipt["service_tier_returned"] == service_tier
    assert receipt["input_tokens"] == 23 and receipt["output_tokens"] == 5
    assert receipt["response_id"] == "response-fixture"


def test_oversized_judge_context_stops_before_judge_call(candidate):
    calls, clients = pricing_clients()
    case = copy.deepcopy(lab.split_cases()["heldout"][0])
    case["expected_answer"] = "Large synthetic reference. " * 1000
    guard = BudgetGuard(max_usd=1)
    with pytest.raises(ValueError, match="bounded standard-context"):
        lab.evaluate_candidate(candidate, [case], guard=guard, **clients)
    assert len(calls["claude"]) == 1 and not calls["judge"]
    assert guard.usage.requests == 1
    assert guard.usage.input_tokens == 11 and guard.usage.output_tokens == 7

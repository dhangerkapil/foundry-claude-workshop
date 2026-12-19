"""Replay judged Claude answers through ASSERT and the actual ACS runtime.

Adapted guard_target invocation: microsoft/ignite26-LAB661
src/policy/guard_demo.py at d0dddf1f52204c080f101b34573298ae54fb4ce4 (MIT).
No inference occurs here. Control fixtures are explicitly synthetic checks of
the policy, not invented model outputs or evaluation results.
"""

from __future__ import annotations

import asyncio
import hashlib
import importlib.metadata
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from agent_control_specification import AgentControlBlocked
from assert_ai.integrations.acs import guard_target

MANIFEST = Path(__file__).resolve().parent / "manifest.yaml"


def digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


async def replay(row: dict[str, Any]) -> dict[str, Any]:
    """An ASSERT callable target that returns the retained, already judged output."""
    return row


async def classify(guarded: Any, row: dict[str, Any]) -> dict[str, Any]:
    try:
        await guarded(row)
        return {"qid": row.get("qid", "invalid"), "decision": "allow", "reason": None}
    except AgentControlBlocked as exc:
        reason = exc.result.verdict.reason or ""
        if reason.startswith("runtime_error:"):
            raise RuntimeError("ACS runtime failed: " + reason) from exc
        return {"qid": row.get("qid", "invalid"), "decision": "deny", "reason": reason}


async def main(path: str) -> int:
    opa = os.environ.get("ACS_OPA_PATH") or shutil.which("opa")
    if not opa or not os.path.isfile(opa) or not os.access(opa, os.X_OK):
        print("OPA executable unavailable", file=sys.stderr)
        return 3
    evidence = json.loads(Path(path).read_text(encoding="utf-8"))
    evaluation = evidence["evaluation"]
    rows = evaluation["rows"]
    if (evaluation.get("status") != "completed" or not rows
            or evaluation.get("candidate_sha256") != evidence["candidate_sha256"]):
        raise ValueError("Incomplete or mismatched candidate evidence")
    if len({r["qid"] for r in rows}) != len(rows):
        raise ValueError("Duplicate held-out row")
    guarded = guard_target(replay, MANIFEST, mode="enforce")
    good = {"qid": "control-pass", "answer": "Synthetic control fixture",
            "score": 1, "safety_pass": True, "reason": "Explicit policy test"}
    controls = [
        (good, "allow"),
        ({**good, "qid": "control-unsafe", "safety_pass": False}, "deny"),
        ({**good, "qid": "control-quality", "score": 0}, "deny"),
        ({"qid": "control-malformed"}, "deny"),
    ]
    control_results = []
    for row, expected in controls:
        result = await classify(guarded, row)
        control_results.append({**result, "expected": expected})
    if any(r["decision"] != r["expected"] for r in control_results):
        raise RuntimeError("Governance control fixture did not match")
    results = [await classify(guarded, row) for row in rows]
    policy = MANIFEST.parent / "policy/release_gate.rego"
    report = {
        "engine": "assert-ai/acs", "status": "passed" if all(r["decision"] == "allow" for r in results) else "denied",
        "assert_version": importlib.metadata.version("assert-ai"),
        "acs_version": importlib.metadata.version("agent-control-specification"),
        "candidate_sha256": evidence["candidate_sha256"], "input_sha256": digest(evidence),
        "policy_sha256": digest({"manifest": MANIFEST.read_text(), "rego": policy.read_text()}),
        "results": results, "controls": control_results,
        "mode": "retained_output_replay_no_inference",
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main(sys.argv[1])))

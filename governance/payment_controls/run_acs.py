"""Evaluate notebook 57's payment-control cases with Agent Control Specification.

Runs in the governance environment on Linux x86_64 only (the ACS wheel is
Linux x86_64 only, and its native runtime calls the ``opa`` executable on PATH
or ``ACS_OPA_PATH``). Reads a JSON list of cases from the file named on the
command line and prints one JSON document with a verdict per case.

Each case is ``{"case_id", "tool", "args", "snapshot", "result"}``. ``result``
is what the host tool would return; it is only produced when the pre-call
verdict allows, and the post-call verdict then inspects it.

Usage (from the repository root, inside the devcontainer or WSL)::

    uv run --locked --project governance python governance/payment_controls/run_acs.py cases.json
"""

from __future__ import annotations

import asyncio
import importlib.metadata
import json
import sys
from pathlib import Path
from typing import Any

from agent_control_specification import AgentControl, AgentControlBlocked, EnforcementMode

MANIFEST = Path(__file__).resolve().parent / "manifest.yaml"


async def _evaluate(control: Any, case: dict[str, Any]) -> dict[str, Any]:
    executed = False

    async def execute(_args: Any = None) -> Any:
        nonlocal executed
        executed = True
        return case.get("result", {"status": "ok"})

    try:
        await control.run_tool(
            case["tool"],
            case["args"],
            execute,
            snapshot=case["snapshot"],
            mode=EnforcementMode.ENFORCE,
        )
        return {"case_id": case["case_id"], "decision": "allow", "reason": None, "tool_ran": executed}
    except AgentControlBlocked as blocked:
        verdict = blocked.result.verdict
        return {
            "case_id": case["case_id"],
            "decision": str(verdict.decision.value),
            "reason": verdict.reason,
            "point": getattr(blocked.intervention_point, "value", str(blocked.intervention_point)),
            "tool_ran": executed,
        }


async def main(cases_path: str) -> int:
    cases = json.loads(Path(cases_path).read_text(encoding="utf-8"))
    control = AgentControl.from_path(str(MANIFEST))
    results = [await _evaluate(control, case) for case in cases]
    print(
        json.dumps(
            {
                "engine": "agent-control-specification",
                "acs_version": importlib.metadata.version("agent-control-specification"),
                "manifest": "governance/payment_controls/manifest.yaml",
                "results": results,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main(sys.argv[1])))

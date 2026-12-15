"""T17 probe: notebook 46 AML-to-SAR workflow with Claude drafting (live).

Runs the workflow once with the Claude drafter, pauses at the analyst review,
then resumes twice from the file checkpoint (analyst approve -> refused,
analyst return -> returned_for_rework). Writes a receipt to the gitignored
``.artifacts/t17/`` folder. No Azure resource is created. Usage::

    .venv\\Scripts\\python.exe scripts/probes/p16_aml_workflow_claude.py [role]
"""

from __future__ import annotations

import asyncio
import json
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fsi_workshop import af_claude  # noqa: E402
from fsi_workshop import aml_workflow as wf  # noqa: E402
from fsi_workshop.budget import BudgetGuard  # noqa: E402

OUT = ROOT / ".artifacts" / "t17"


def step(msg: str) -> None:
    print(datetime.now(UTC).strftime("%H:%M:%S"), msg, flush=True)


async def main(role: str) -> dict:
    step("building client")
    client, spec = af_claude.foundry_chat_client(role)
    ledger = af_claude.RunLedger(guard=BudgetGuard(max_usd=0.03, max_requests=3, label="46"), spec=spec)
    drafter = wf.sar_agent(client, ledger)
    ckpt = ROOT / wf.CHECKPOINT_DIR / "probe"
    shutil.rmtree(ckpt, ignore_errors=True)
    storage = wf.checkpoint_storage(ckpt)
    alert = wf.AlertRef("AML-2026-5001")
    step("run to analyst review")
    run = await asyncio.wait_for(wf.build_workflow(agent=drafter, storage=storage).run(alert), timeout=240)
    [req] = run.get_request_info_events()
    latest = await storage.get_latest(workflow_name=wf.WORKFLOW_NAME)
    outcomes = {}
    for label, dec in {
        "analyst_approve": wf.AnalystDecision("approve", "A. Analyst", "analyst", "Looks right."),
        "analyst_return": wf.AnalystDecision("return", "A. Analyst", "analyst", "Add baseline."),
    }.items():
        res = await wf.build_workflow(agent=drafter, storage=storage).run(
            checkpoint_id=latest.checkpoint_id, responses={req.request_id: dec})
        out = res.get_outputs()[0]
        outcomes[label] = {"status": out.status, "notes": out.notes}
        step(f"{label}: {out.status}")
    return {
        "ts": datetime.now(UTC).isoformat(timespec="seconds"),
        "role": role,
        "deployment": spec.deployment,
        "state_at_pause": run.get_final_state().value,
        "request_id": req.request_id,
        "narrative": req.data.narrative,
        "grounding": req.data.grounding,
        "outcomes": outcomes,
        "model_calls": ledger.model_calls,
        "usage": ledger.guard.usage.as_dict(),
        "summary": ledger.guard.summary(),
    }


if __name__ == "__main__":
    import faulthandler
    faulthandler.dump_traceback_later(300, repeat=True)
    receipt = asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "small"))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"p16-aml-workflow-{receipt['ts'].replace(':', '')}.json"
    path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    print("receipt:", path.relative_to(ROOT))

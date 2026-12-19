"""T17 probe: Agent Framework harness agent with skills on Claude in Foundry (notebook 47).

Runs steps 4 and 5 of notebook 47 once: a concentration question (skill load
plus scoring tool) and a mandate review that should end in a
``propose_rebalance`` approval request, which the probe approves. Writes a
receipt to the gitignored ``.artifacts/t17/`` folder. No Azure resource is
created and nothing is traded. Usage::

    .venv\\Scripts\\python.exe scripts/probes/p17_harness_research_claude.py [role]
"""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fsi_workshop import af_claude  # noqa: E402
from fsi_workshop import research_harness as rh  # noqa: E402
from fsi_workshop.budget import BudgetGuard  # noqa: E402

OUT = ROOT / ".artifacts" / "t17"


def step(msg: str) -> None:
    print(datetime.now(UTC).strftime("%H:%M:%S"), msg, flush=True)


async def main(role: str) -> dict:
    step("building client")
    client, spec = af_claude.foundry_chat_client(role)
    ledger = rh.HarnessLedger(guard=BudgetGuard(max_usd=0.08, max_requests=16, label="47"), spec=spec)
    agent = rh.build_harness(client, ledger)
    session = agent.create_session()
    step("turn 1: concentration")
    r1 = await asyncio.wait_for(agent.run(
        "Before Quentin's review: how concentrated is his account, and is any single holding a concern?",
        session=session), timeout=240)
    step(f"answered; model calls={len(ledger.model_calls)} tool calls={len(ledger.tool_calls)}")
    step("turn 2: mandate review")
    r2 = await asyncio.wait_for(agent.run(
        "Is the account within mandate IPS-10016? If not, prepare what I need to fix it.",
        session=session), timeout=240)
    requests = rh.approval_requests(r2)
    approvals = [{"tool": q.function_call.name, "arguments": q.function_call.parse_arguments()} for q in requests]
    final = None
    if requests:
        step("approving the first request as the advisor")
        r3 = await asyncio.wait_for(agent.run(rh.approval_message(requests[0], approved=True), session=session),
                                    timeout=240)
        final = r3.text
    step(f"done; model calls={len(ledger.model_calls)} tool calls={len(ledger.tool_calls)}")
    return {
        "ts": datetime.now(UTC).isoformat(timespec="seconds"),
        "role": role,
        "model": spec.model_id or spec.deployment,
        "packages": {p: version(p) for p in ("agent-framework-core", "agent-framework-anthropic", "anthropic")},
        "turn1": r1.text,
        "turn2": r2.text,
        "approval_requests": approvals,
        "after_approval": final,
        "proposals": ledger.proposals,
        "tool_calls": ledger.tool_calls,
        "model_calls": ledger.model_calls,
        "usage": ledger.guard.usage.as_dict(),
    }


if __name__ == "__main__":
    import faulthandler
    faulthandler.dump_traceback_later(600, repeat=True)  # diagnose a stalled run on a saturated host
    receipt = asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "small"))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"p17-harness-{receipt['ts'].replace(':', '')}.json"
    path.write_text(json.dumps(receipt, indent=2, default=str), encoding="utf-8")
    print(json.dumps(receipt, indent=2, default=str))
    print("receipt:", path.relative_to(ROOT))

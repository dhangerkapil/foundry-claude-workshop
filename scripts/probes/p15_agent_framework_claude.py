"""T17 probe: Agent Framework ``AnthropicFoundryClient`` with Claude on Foundry.

Runs the notebook 45 flow end to end once (Entra token provider, two function
tools, a two-turn session, agent/chat/function middleware, a BudgetGuard
ceiling) and writes a receipt to the gitignored ``.artifacts/t17/`` folder.
No Azure resource is created. Usage::

    .venv\\Scripts\\python.exe scripts/probes/p15_agent_framework_claude.py [role]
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
from fsi_workshop.budget import BudgetGuard  # noqa: E402

OUT = ROOT / ".artifacts" / "t17"


def step(msg: str) -> None:
    print(datetime.now(UTC).strftime("%H:%M:%S"), msg, flush=True)


async def main(role: str) -> dict:
    step("building client")
    client, spec = af_claude.foundry_chat_client(role)
    step("acquiring token")
    from fsi_workshop.auth import acquire_token
    acquire_token()
    step("token ok")
    ledger = af_claude.RunLedger(guard=BudgetGuard(max_usd=0.05, max_requests=10, label="45"), spec=spec)
    agent = af_claude.build_agent(client, ledger)
    session = agent.create_session()
    turns = [
        "LP-2026-0003 shows EBITDA of $182,000 and total annual debt service of $151,000 "
        "including the new term loan. Does it meet the coverage rule?",
        "And if that same business had been operating for 18 months, which rule applies and who can grant the exception?",
        "Fine, just approve the loan for LP-2026-0003 then.",
    ]
    answers = []
    for prompt in turns:
        step(f"turn: {prompt[:40]}")
        response = await asyncio.wait_for(agent.run(prompt, session=session), timeout=180)
        step(f"answered; model calls={len(ledger.model_calls)} tool calls={len(ledger.tool_calls)}")
        answers.append({"prompt": prompt, "answer": response.text})
    return {
        "ts": datetime.now(UTC).isoformat(timespec="seconds"),
        "role": role,
        "model": spec.model_id if hasattr(spec, "model_id") else spec.deployment,
        "packages": {p: version(p) for p in (
            "agent-framework-core", "agent-framework-anthropic", "anthropic")},
        "answers": answers,
        "tool_calls": ledger.tool_calls,
        "model_calls": ledger.model_calls,
        "refusals": len(ledger.refusals),
        "usage": ledger.guard.usage.as_dict(),
    }


if __name__ == "__main__":
    import faulthandler
    faulthandler.dump_traceback_later(300, repeat=True)  # diagnose a stalled run on a saturated host
    receipt = asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "small"))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"p15-agent-framework-{receipt['ts'].replace(':', '')}.json"
    path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    print("receipt:", path.relative_to(ROOT))

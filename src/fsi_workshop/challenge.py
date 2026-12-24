"""Offline Meridian release exercise. Run with python -m fsi_workshop.challenge."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from fsi_workshop import payment_controls as pc
from fsi_workshop.config import repo_root
from fsi_workshop.data import load_text

WIRE = "PAY-2026-120003"
ACTORS = {"person": "human", "ai_agent": "agent"}
OWNERS = ("Payments operations lead", "Payments control owner", "Treasury manager")
ARTIFACT = Path(".artifacts/payment-challenge/board-import.json")
EXPLANATIONS = {
    "below": "Below $10,000 a human can release once the other checks pass.",
    "threshold": "At $10,000 or more the maker needs an eligible independent human checker.",
    "checked": "PAYCHK-03 is independent of the maker and eligible to approve this amount.",
    "agent": "An AI agent can prepare a request but can never approve or release a payment.",
}


def release_cases(
    payments: dict[str, dict[str, Any]], approvers: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """Vary one input at a time on copies of Tidewater's D07 wire for lab 57."""
    wire = payments[WIRE]
    rows = []
    for case_id, amount, actor_id, approvals in (
        ("below", 9_999, "PAYOPS-02", 0),
        ("threshold", 10_000, "PAYOPS-02", 0),
        ("checked", 10_000, "PAYOPS-02", 1),
        ("agent", 10_000, "AGT-016", 1),
    ):
        payment = {**wire, "amount": amount, "approvals": wire["approvals"][:approvals]}
        snapshot = pc.build_snapshot(payment, approvers, actor_id, tool="release_payment")
        args = {"payment_id": WIRE, "amount": amount}
        verdict = pc.reference_verdict("release_payment", args, snapshot)
        rows.append({
            "id": case_id,
            "amount": amount,
            "actor": ACTORS[snapshot["actor"]["kind"]],
            "checkers": len(pc.valid_checkers(snapshot, amount)),
            "decision": verdict["decision"],
            "reason": verdict["reason"],
        })
    return rows


def _choice(prompt: str, options: tuple[str, ...]) -> str:
    while True:
        answer = input(f"{prompt} [{'/'.join(options)}] ").strip().lower()
        if answer in options:
            return answer
        print("Choose one of the listed options.")


def _predict(change: str, row: dict[str, Any]) -> None:
    print(f"\n{change}")
    print(f"${row['amount']:,} | {row['actor']} requests release | "
          f"eligible checker approvals {row['checkers']}")
    guess = _choice("Predict the gate's decision", ("allow", "deny"))
    decision = row["decision"]
    reason = f" ({row['reason']})" if row["reason"] else ""
    feedback = "Correct." if guess == decision else f"You chose {guess}."
    print(f"{feedback} The gate says {decision}{reason}. {EXPLANATIONS[row['id']]}")


def handoff(rows: list[dict[str, Any]], owner: str) -> dict[str, Any]:
    """Use lab 62's catalog and validator, labelling this separate simulation."""
    from fsi_workshop.capstone import board_import

    if owner not in OWNERS:
        raise ValueError("Choose a human payments role.")
    evidence = [
        f"${r['amount']:,} {r['actor']}, {r['checkers']} checker(s) -> {r['decision']}"
        + (f" ({r['reason']})" if r["reason"] else "")
        for r in rows
    ]
    entry = {
        "status": "not-reviewed",
        "suggestedStatus": "follow-up",
        "owner": owner,
        "targetDate": "2027-01-15",
        "evidence": "POL-PAY-001 release simulation. " + ". ".join(evidence) + ". No payment made.",
        "notes": "Screening, funds and duplicate checks assumed passed. Compare the lab 57 "
                 "receipt with lab 62's payment evidence and confirm who can release.",
    }
    result = board_import({"TLS-002": entry}, exported_on=pc.BUSINESS_DATE)
    result["workshopImport"]["metadata"]["source"] = "fsi-workshop payment challenge (Python)"
    return result


def play() -> None:
    rows = release_cases(*pc.load_payment_ops())
    if json.loads(load_text("payment_challenge.json")) != {"cases": rows}:
        raise ValueError("Payment cases differ from lab 57. Check the synthetic data.")
    cases = {row["id"]: row for row in rows}
    print(f"Meridian | Synthetic payments desk | Scenario date {pc.BUSINESS_DATE}")
    print("Tidewater Provisions LLC needs a $10,000 wire released. Would you let it through?")
    print("Try four variations on one wire. No payment made. Assume")
    print("sanctions/name screening, funds and duplicate checks already passed.")
    _predict("Start with the original request.", cases["threshold"])
    first = _choice("Change one input first. 1 = lower to $9,999, 2 = add a checker", ("1", "2"))
    order = ("below", "checked") if first == "1" else ("checked", "below")
    for key in order:
        change = "lower only the amount" if key == "below" else "add one checker approval"
        _predict(f"From the original request, {change}.", cases[key])
    _predict("Keep the checked $10,000 request. Switch only the actor to AGT-016.", cases["agent"])

    print("\nDebrief: Tidewater's name screen fell below the alert threshold. An open case")
    print("still holds its separate $650,000 loan packet under CP-8 until Financial Crime")
    print("Compliance clears it. Explain why a payment decision cannot clear that hold.")
    print("\nWho owns the human follow-up on TLS-002?")
    for number, role in enumerate(OWNERS, 1):
        print(f"{number}. {role}")
    owner = OWNERS[int(_choice("Choose a role", ("1", "2", "3"))) - 1]
    result = handoff(rows, owner)
    path = repo_root() / ARTIFACT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Saved {ARTIFACT.as_posix()} for {owner}.")
    print("On the workshop board, choose Merge with my entries, then Import file.")
    print("Open TLS-002. Confirm the owner and date. Follow-up is suggested only.")
    print("The task stays Not Reviewed. Compare lab 57's gate with lab 62's evidence.")


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        play()
    except (EOFError, KeyboardInterrupt):
        print("\nStopped before completing the challenge.", file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(f"Could not finish the challenge. {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

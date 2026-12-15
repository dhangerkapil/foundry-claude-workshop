"""Probe 3: per-model thinking modes on the Claude 5.5 deployments.

Sends one tiny request per ``thinking`` value to the Haiku and Sonnet 5.5
deployments, and at most two to Opus 5.5 (its deployment is shared with other
work). Records the HTTP status, the exact service error and the order of the
returned content blocks. ``enabled`` needs ``budget_tokens >= 1024`` and a
larger ``max_tokens``; Anthropic documents it as rejected on every 5.5 model.

Usage::

    python scripts/probes/p03_thinking_modes.py
"""

from __future__ import annotations

import argparse
from typing import Any

from _common import PROMPT_OK, deployment, error_message, post_messages, utc_now, write_receipt

CASES: dict[str, dict[str, Any] | None] = {
    "omitted": None,
    "adaptive": {"type": "adaptive"},
    "adaptive-summarized-low": {"type": "adaptive", "display": "summarized"},
    "enabled-1024": {"type": "enabled", "budget_tokens": 1024},
    "between_tools": {"type": "between_tools"},
    "disabled": {"type": "disabled"},
}
# Opus 5.5 also serves other work on the reference account: one positive and one
# documented-negative call only.
OPUS_CASES = ("adaptive", "disabled")


def body_for(model: str, case: str, max_tokens: int) -> dict[str, Any]:
    body: dict[str, Any] = {
        "model": model,
        "max_tokens": 1088 if case.startswith("enabled") else max_tokens,
        "messages": [{"role": "user", "content": PROMPT_OK}],
    }
    thinking = CASES[case]
    if thinking is not None:
        body["thinking"] = thinking
    if case.endswith("-low"):
        body["output_config"] = {"effort": "low"}
    return body


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roles", default="small,sonnet,opus")
    parser.add_argument("--max-tokens", type=int, default=64)
    args = parser.parse_args()

    results: list[dict[str, Any]] = []
    for role in args.roles.split(","):
        model = deployment(role)
        cases = OPUS_CASES if role == "opus" else tuple(CASES)
        for case in cases:
            outcome = post_messages(body_for(model, case, args.max_tokens))
            outcome.pop("body", None)
            results.append({"role": role, "deployment": model, "case": case, **outcome})
            detail = outcome.get("content_types") if outcome["status"] < 400 else error_message(outcome)
            print(f"{role:>6} {case:>24}: HTTP {outcome['status']} {outcome.get('stop_reason') or ''} {detail}")
    path = write_receipt("p03-thinking", {"probe": "p03-thinking-modes", "at": utc_now(),
                                          "anthropic_version": "2026-10-21", "results": results})
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

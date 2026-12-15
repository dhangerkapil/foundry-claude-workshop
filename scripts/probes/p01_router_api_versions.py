"""Probe 1: anthropic-version 2023-06-01 vs 2026-10-21 through the model router.

The direct path (a Claude deployment called by name) is already recorded in
``docs/probes/claude-foundry-2026-12-14.md``. This probe sends the same tiny
Messages request to model router, once with ``model="auto"`` and once with the
router deployment name, under both API versions, and records which Claude
model answered (``message.model``) or the exact service error.

Usage::

    python scripts/probes/p01_router_api_versions.py --router-deployment model-router
"""

from __future__ import annotations

import argparse

from _common import PROMPT_OK, post_messages, utc_now, write_receipt

VERSIONS = ("2023-06-01", "2026-10-21")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--router-deployment", default="model-router")
    parser.add_argument("--include-auto", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--max-tokens", type=int, default=32)
    args = parser.parse_args()

    targets = (["auto"] if args.include_auto else []) + [args.router_deployment]
    cases = []
    for model in targets:
        for version in VERSIONS:
            body = {
                "model": model,
                "max_tokens": args.max_tokens,
                "messages": [{"role": "user", "content": PROMPT_OK}],
            }
            outcome = post_messages(body, anthropic_version=version)
            cases.append({"model_requested": model, "anthropic_version": version, **outcome})
            answered = outcome.get("model") or outcome.get("error")
            print(f"{model:>20} {version}: HTTP {outcome['status']} -> {answered}")
    path = write_receipt("p01-router", {"probe": "p01-router-api-versions", "at": utc_now(), "cases": cases})
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

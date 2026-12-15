"""Probe 4: Anthropic's server-side web fetch tool on Claude Hosted on Azure.

Anthropic documents that Azure-hosted deployments support only the basic
``web_fetch_20250910`` tool version. This probe sends that version to the Haiku
and Sonnet 5.5 deployments, restricted to one public test page, and sends the
newer ``web_fetch_20260318`` version once to Haiku as a negative control.

Usage::

    python scripts/probes/p04_web_fetch.py
"""

from __future__ import annotations

import argparse
from typing import Any

from _common import deployment, error_message, post_messages, utc_now, write_receipt

URL = "https://example.com/"
PROMPT = (
    f"Use the web_fetch tool once to fetch {URL} and then reply with only the text "
    "of the page's main heading."
)
CASES = (("small", "web_fetch_20250910"), ("sonnet", "web_fetch_20250910"),
         ("small", "web_fetch_20260318"))


def body_for(model: str, tool_type: str, max_tokens: int) -> dict[str, Any]:
    return {
        "model": model,
        "max_tokens": max_tokens,
        "output_config": {"effort": "low"},
        "messages": [{"role": "user", "content": PROMPT}],
        "tools": [{
            "type": tool_type,
            "name": "web_fetch",
            "max_uses": 1,
            "allowed_domains": ["example.com"],
            "max_content_tokens": 2000,
        }],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-tokens", type=int, default=256)
    args = parser.parse_args()

    results: list[dict[str, Any]] = []
    for role, tool_type in CASES:
        model = deployment(role)
        outcome = post_messages(body_for(model, tool_type, args.max_tokens))
        body = outcome.pop("body", None) or {}
        fetch_results = [
            {"type": block.get("type"),
             "content_type": (block.get("content") or {}).get("type"),
             "error_code": (block.get("content") or {}).get("error_code"),
             "url": (block.get("content") or {}).get("url")}
            for block in body.get("content", [])
            if block.get("type") == "web_fetch_tool_result"
        ]
        results.append({"role": role, "deployment": model, "tool": tool_type,
                        "fetch_results": fetch_results, **outcome})
        detail = (outcome.get("content_types"), fetch_results, outcome.get("text")) \
            if outcome["status"] < 400 else error_message(outcome)
        print(f"{role:>6} {tool_type}: HTTP {outcome['status']} {outcome.get('stop_reason') or ''} {detail}")
    path = write_receipt("p04-web-fetch", {"probe": "p04-web-fetch", "at": utc_now(),
                                           "anthropic_version": "2026-10-21", "results": results})
    print(f"receipt: {path.relative_to(path.parents[3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

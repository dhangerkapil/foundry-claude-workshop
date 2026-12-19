"""Import the fixed historical 2026-08-30 observations into compatibility YAML.

This history-only importer makes no model requests. Its dated deployment names
and observed behavior describe that earlier run, not the current workshop lineup.
It never replaces existing live evidence and must not be used to claim a new run.

The matrix is built from documentation. Documentation and reality disagree more
often than anyone would like, so rows that we have actually exercised against
the live Foundry endpoint carry a `live_evidence` block recording what the
endpoint really did, on what date, against which deployment.

This is deliberately a separate field from `evidence`. `evidence` is what the
primary source claims. `live_evidence` is what happened. Collapsing them would
destroy the distinction that makes the matrix worth trusting - a reader needs to
know whether a row is documented, observed, or both.

REJECTED: editing the YAML by hand. Ninety-nine rows and a schema contract test
make hand-editing a reliable way to introduce a silent indentation bug.

REJECTED: round-tripping the whole file through PyYAML. safe_dump reflows every
row, discards the section comments that make a 90KB file navigable, and would
produce a diff nobody can review. This script does targeted text insertion at a
known anchor instead.

Usage:
    python scripts/merge_live_evidence.py [--dry-run]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "config" / "compatibility.yaml"

RUN_DATE = "2026-08-30"
DEPLOYMENTS = "claude-sonnet-5 and claude-opus-5, Foundry resource in eastus2, anthropic SDK 1.0.0"

# capability id -> the observed-behaviour paragraph.
LIVE: dict[str, str] = {
    "sampling-controls-current-models": (
        "Confirmed, and the failure has two distinct layers that are easy to "
        "confuse. In anthropic 1.0.0 `temperature` and `top_k` are not "
        "parameters of `Messages.create` at all, so passing either raises a "
        "client-side TypeError and no request is ever sent. Calling the same "
        "endpoint over raw HTTPS, bypassing the SDK, returns HTTP 400 with "
        "\"`temperature` is deprecated for this model\". A team that only tries "
        "the SDK will conclude the SDK is broken; a team that only reads the "
        "docs will expect a 400 they never see."
    ),
    "extended-thinking-legacy": (
        "Confirmed live. `thinking: {type: \"enabled\", budget_tokens: N}` "
        "returns HTTP 400 on claude-sonnet-5. The replacement is "
        "`type: \"adaptive\"`."
    ),
    "adaptive-thinking": (
        "Confirmed live: `thinking: {type: \"adaptive\"}` returns HTTP 200. "
        "The important and undocumented part is that it is NON-DETERMINISTIC. "
        "Identical input on consecutive runs produced a response whose first "
        "content block was a `thinking` block on one run and a `text` block on "
        "the next. Any code that does `response.content[0].text` will crash "
        "intermittently in a way that looks like a flaky network. Always "
        "iterate content blocks and switch on `block.type`."
    ),
    "effort": (
        "Confirmed live: `output_config: {effort: \"low\"}` returns HTTP 200 on "
        "claude-sonnet-5 alongside adaptive thinking."
    ),
    "token-counting": (
        "Confirmed live, with a caveat worth teaching. On a measured comparison "
        "the `count_tokens` endpoint and the subsequent `messages` call both "
        "reported 297 input tokens - an exact match, not an approximation. Do "
        "not build cost tooling that assumes a systematic delta in either "
        "direction; measure it for your own prompt shapes."
    ),
    "prompt-caching": (
        "Proven live, including the failure mode. With the stable 10-K document "
        "placed before volatile per-request text, run 1 reported "
        "cache_creation_input_tokens=1,675 and run 2 reported "
        "cache_read_input_tokens=1,675 - a real hit. With the same content but "
        "volatile text placed FIRST, run 1 reported cache_creation 1,706 and "
        "run 2 reported cache_creation 1,698, never a read. Volatile-first pays "
        "the cache-write premium on every single request and never collects, "
        "which is strictly worse than not setting cache_control at all. The "
        "test document was 1,676 tokens against Sonnet's 1,024-token minimum, "
        "so the margin is thin enough that a small edit can silently drop a "
        "prompt below the threshold."
    ),
    "prompt-cache-invalidation": (
        "Observed live as the direct consequence of block ordering: moving "
        "volatile content ahead of the cached prefix invalidated it on every "
        "request. See the `prompt-caching` live evidence for the measured "
        "token counts."
    ),
    "agent-sdk-query-entry-point": (
        "Verified working against Foundry. `claude_agent_sdk.query()` with "
        "`ClaudeAgentOptions(model=\"claude-sonnet-5\")` returned a correct "
        "answer through the Foundry Anthropic endpoint. The SDK reads "
        "`ANTHROPIC_BASE_URL` and `ANTHROPIC_AUTH_TOKEN` - DIFFERENT variable "
        "names from the Messages API labs, which use "
        "`ANTHROPIC_FOUNDRY_BASE_URL` plus an Azure token provider. Two things "
        "make this fragile in a bank: the CLI accepts a static token string "
        "rather than a refreshing provider, so a session outlives its token "
        "after about an hour; and `ANTHROPIC_SMALL_FAST_MODEL` must be pointed "
        "at an existing deployment, because the default Haiku name does not "
        "exist in a tenant that only has Opus and Sonnet and the CLI fails at "
        "startup."
    ),
    "agent-sdk-cost-usage-reporting": (
        "Verified, and the number is the story. A single one-turn query with "
        "`allowed_tools=[]` asking one short question reported "
        "input_tokens=2,452, cache_creation_input_tokens=29,877, "
        "output_tokens=38 and total_cost_usd=0.0800. That is 32,329 input "
        "tokens for a trivial question, because the Claude Code harness ships "
        "a large system prompt and tool schema on every cold session. The "
        "equivalent Messages API call in notebooks 02-05 used about 300 input tokens, "
        "so the harness costs roughly 100x the input for the same question. "
        "On the reference Sonnet deployment at 20,000 TPM, ONE cold Agent SDK "
        "session exceeds the entire per-minute budget. Plan Agent SDK labs on "
        "Opus, or stagger them, or expect immediate 429s. The harness is worth "
        "paying for when you need the harness; it is a poor way to ask a "
        "question."
    ),
}


def _indent(text: str, spaces: int = 6) -> str:
    """Wrap to 96 columns and indent for a YAML block scalar."""
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        if current and len(current) + 1 + len(word) > 96 - spaces:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    pad = " " * spaces
    return "\n".join(pad + ln for ln in lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    text = TARGET.read_text(encoding="utf-8")
    added, skipped, not_found = [], [], []

    for cap, observation in LIVE.items():
        anchor = f"- capability: {cap}\n"
        idx = text.find(anchor)
        if idx == -1:
            not_found.append(cap)
            continue

        # Row body runs to the next top-level "- capability:" or end of file.
        nxt = text.find("\n  - capability:", idx + len(anchor))
        end = nxt if nxt != -1 else len(text)
        body = text[idx:end]

        if "live_evidence:" in body:
            skipped.append(cap)
            continue

        # Insert immediately before `workshop_treatment:` so the observed
        # behaviour sits next to the documented evidence it qualifies.
        m = re.search(r"\n(\s*)workshop_treatment:", body)
        if not m:
            not_found.append(cap)
            continue

        block = (
            f"\n{m.group(1)}live_verified: {RUN_DATE}"
            f"\n{m.group(1)}live_deployments: \"{DEPLOYMENTS}\""
            f"\n{m.group(1)}live_evidence: >-\n{_indent(observation)}"
        )
        new_body = body[: m.start()] + block + body[m.start():]
        text = text[:idx] + new_body + text[end:]
        added.append(cap)

    print(f"added live evidence to {len(added)} row(s): {', '.join(added) or '-'}")
    if skipped:
        print(f"already present, left alone: {', '.join(skipped)}")
    if not_found:
        print(f"NOT FOUND (check the capability id): {', '.join(not_found)}")

    if args.dry_run:
        print("dry run, nothing written")
        return 1 if not_found else 0

    if added:
        TARGET.write_text(text, encoding="utf-8")
        print(f"wrote {TARGET.relative_to(ROOT)}")

    return 1 if not_found else 0


if __name__ == "__main__":
    sys.exit(main())

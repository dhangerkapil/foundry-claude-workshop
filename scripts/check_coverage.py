"""Check that every capability the workshop claims to teach is actually taught.

The compatibility matrix marks each capability with a `workshop_treatment`:
`core`, `extension`, `demo`, `gated` or `excluded`. That field is a promise. This
script checks the promise against the notebooks, so "the workshop covers all of
Claude" is a measurement rather than a claim.

Matching is deliberately crude - it looks for the capability id and a set of
derived search terms in notebook specs, lab READMEs and lab scripts. Crude
matching produces false positives, so a PASS here means "something in the repo
mentions this", not "this is taught well". It is a floor, not a ceiling.

REJECTED: requiring an explicit `taught_in:` field on every matrix row. It is
more precise and it is what a mature repo should have, but it means 99 rows of
hand-maintained cross-references that go stale the first time a notebook is
renamed. The crude search finds the renames for free.

REJECTED: treating `excluded` rows as failures. A capability that is
deliberately out of scope, with a stated reason, is a decision - not a gap.

Usage:
    python scripts/check_coverage.py
    python scripts/check_coverage.py --strict   # exit 1 on any core gap
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

if __package__:
    from .workshop_catalog import iter_markdown, published_notebooks
else:
    from workshop_catalog import iter_markdown, published_notebooks

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "config" / "compatibility.yaml"

SEARCH_ROOTS = [
    ROOT / "notebooks_src",
    ROOT / "00-setup",
    ROOT / "docs",
]
# Every capability folder holding notebooks. Derived rather than listed so a
# new folder is covered the moment it exists.
SEARCH_ROOTS += sorted(
    p for p in ROOT.iterdir()
    if p.is_dir() and re.match(r"^\d\d-", p.name) and p.name != "00-setup"
)
# Capability ids are kebab-case and often do not appear verbatim in prose.
# These map an id to extra terms that mean the same thing to a reader.
ALIASES: dict[str, list[str]] = {
    # --- model API -----------------------------------------------------
    "sampling-controls-current-models": ["temperature", "top_k", "top_p"],
    "extended-thinking-legacy": ["thinking", "budget_tokens"],
    "adaptive-thinking": ["adaptive"],
    "effort": ["output_config", "effort"],
    "prompt-caching": ["cache_control", "cache_read", "cache_creation"],
    "prompt-cache-invalidation": ["cache_control", "cache ordering"],
    "token-counting": ["count_tokens"],
    "tokenizer-generation": ["tokenizer", "count_tokens"],
    "stop-reason-values": ["stop_reason"],
    "messages-history-multiturn": ["multi-turn", "conversation", "messages.append"],
    "image-input-sources": ["base64", "media_type", "image"],
    "tool-use-client-side": ["tool_use", "tool_result"],
    "tool-choice-control": ["tool_choice"],
    "strict-tool-use": ["strict"],
    "streaming": ["stream", "stream=true"],
    "structured-outputs": ["response_format", "json_schema", "output_format"],
    "citations": ["citations"],
    "pdf-support": ["application/pdf", "document"],
    "vision": ["image", "base64", "media_type"],
    "system-prompt": ["system="],
    "stop-sequences": ["stop_sequences"],
    "server-side-fallback": ["fallback"],
    "fallback-credit": ["fallback"],
    "batch": ["batches"],
    "claude-embeddings": ["embedding"],
    # --- platform ------------------------------------------------------
    "auth-entra-id": ["entra", "defaultazurecredential", "bearer"],
    "auth-rbac-roles": ["rbac", "cognitive services user", "role assignment"],
    "quota-limits": ["tpm", "tokens per minute", "429", "rate limit"],
    "region-availability": ["eastus2", "east us 2", "region"],
    "ccu-billing": ["cost", "pricing", "per mtok"],
    "foundry-content-filtering": ["content filter", "guardrail"],
    # Notebook 34 teaches both of these, but under the names the platform actually
    # uses rather than the ids the matrix uses. The /assistants rejection is
    # taught as a named incompatibility, which is coverage, not a gap.
    "foundry-prompt-agents-claude": ["prompt agent", "create_agent", "prompt agents"],
    "foundry-responses-api-claude": ["/assistants", "assistants api", "invalid_deployment"],
    # The SDK track exercises this heavily, but never under its kebab id.
    # Deliberately NOT adding an alias for agent-framework-anthropic-provider:
    # roadmap modules 09 and 10 are unbuilt, so it really is prose-only and
    # should keep showing up as a gap until they exist.
    "claude-agent-sdk-on-foundry": ["claude_agent_sdk", "claudesdkclient", "claudeagentoptions"],
    # Governance and procurement facts. Each alias below was confirmed to
    # appear in the lab corpus BEFORE being added here - an alias invented to
    # turn a gap green invalidates the coverage result.
    "one-million-context": ["1,000,000-token", "1m window", "context-1m-2025-08-07"],
    "inference-geo-parameter": ["inference_geo", "data zone standard"],
    "zero-data-retention": ["zdr", "zero data retention"],
    "subscription-eligibility": ["free trial", "subscription type", "csp"],
    "marketplace-terms-attestation": [
        "marketplace terms",
        "modelproviderdata",
        "az term accept",
    ],
    "teardown-quota-hold": ["--purge", "soft-delete", "list-deleted"],
    "claude-code-default-deployments": [
        "default deployment names",
        "anthropic_small_fast_model",
    ],
    # --- Agent SDK -----------------------------------------------------
    "agent-sdk-query-entry-point": ["query(", "from claude_agent_sdk"],
    "agent-sdk-streaming-client": ["claudesdkclient", "receive_response"],
    "agent-sdk-setting-sources": ["setting_sources"],
    "agent-sdk-mcp-server-configuration": ["mcp_servers", "mcp server"],
    "agent-sdk-cost-usage-reporting": ["total_cost_usd", "usage"],
    "agent-sdk-file-checkpointing": ["checkpoint", "rewind"],
    "agent-sdk-permissions": ["can_use_tool", "allowed_tools", "permission"],
    "agent-sdk-hooks": ["hook", "pretooluse", "posttooluse"],
    "agent-sdk-subagents": ["subagent", "agents="],
    "agent-sdk-sessions": ["session", "resume", "fork"],
    "agent-sdk-plugins": ["plugin"],
    "agent-framework-anthropic-provider": ["anthropicfoundryclient"],
    # --- generic -------------------------------------------------------
    "mcp": ["mcp"],
    "bash-tool": ["bash"],
    "text-editor-tool": ["text_editor", "str_replace"],
    "memory-tool": ["memory"],
    "skills": ["skill"],
}


def _terms(capability: str) -> list[str]:
    terms = {capability, capability.replace("-", "_"), capability.replace("-", " ")}
    terms.update(ALIASES.get(capability, []))
    # A long kebab id rarely appears verbatim; its distinctive words often do.
    words = [w for w in capability.split("-") if len(w) > 4]
    if len(words) >= 2:
        terms.add(" ".join(words[-2:]))
    return sorted(t for t in terms if len(t) >= 4)


def _corpus() -> str:
    chunks: list[str] = []
    for path in iter_markdown(ROOT):
        if any(path.is_relative_to(root) for root in SEARCH_ROOTS):
            chunks.append(path.read_text(encoding="utf-8").lower())
    for root in SEARCH_ROOTS:
        if not root.exists():
            continue
        if root == ROOT / "notebooks_src":
            chunks.append(_notebook_corpus())
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() == ".py" and path.is_file():
                try:
                    chunks.append(path.read_text(encoding="utf-8").lower())
                except (OSError, UnicodeDecodeError):
                    continue
    return "\n".join(chunks)


def _notebook_corpus() -> str:
    """Only the executable notebook specs - no READMEs, no scripts.

    The wider corpus answers "is this taught anywhere". This narrower one
    answers "can a learner run it", which is a different and harder question.
    Some capabilities are legitimately prose-only (procurement eligibility,
    data-retention terms), so this is reported rather than gated - but it is
    reported every run, because the gap between the two numbers measures how
    much of the matrix is hands-on.
    """
    chunks: list[str] = []
    src = ROOT / "notebooks_src"
    if src.exists():
        for notebook in published_notebooks(repo_root=ROOT):
            path = src / notebook.relative_to(ROOT).with_suffix(".py")
            try:
                chunks.append(path.read_text(encoding="utf-8").lower())
            except (OSError, UnicodeDecodeError):
                continue
    return "\n".join(chunks)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 if any core or extension capability is uncovered")
    args = ap.parse_args()

    data = yaml.safe_load(MATRIX.read_text(encoding="utf-8"))
    caps = data["capabilities"]
    corpus = _corpus()

    if not corpus:
        print("no notebook or lab content found - nothing to check against")
        return 1

    buckets: dict[str, list[tuple[str, bool]]] = {}
    for cap in caps:
        treatment = str(cap.get("workshop_treatment") or "unset")
        covered = any(re.search(re.escape(t), corpus) for t in _terms(cap["capability"]))
        buckets.setdefault(treatment, []).append((cap["capability"], covered))

    print(f"checked {len(caps)} capabilities against "
          f"{len(published_notebooks(repo_root=ROOT))} notebook specs "
          "plus lab READMEs and scripts\n")

    print("| Treatment | Total | Mentioned | Not found |")
    print("| --- | ---: | ---: | ---: |")
    for treatment in sorted(buckets):
        rows = buckets[treatment]
        hit = sum(1 for _, c in rows if c)
        print(f"| {treatment} | {len(rows)} | {hit} | {len(rows) - hit} |")
    print()

    # `excluded` is a decision, not a gap. `demo` and `gated` are shown or
    # blocked, so absence there is expected. Only core and extension are
    # promises the workshop has to keep.
    gaps: list[tuple[str, str]] = []
    for treatment in ("core", "extension"):
        for cap, covered in buckets.get(treatment, []):
            if not covered:
                gaps.append((treatment, cap))

    if gaps:
        print(f"{len(gaps)} capability(ies) marked core or extension are not "
              "mentioned anywhere in the lab content:\n")
        for treatment, cap in gaps:
            print(f"  [{treatment}] {cap}")
        print("\nEither teach it, or change its workshop_treatment in "
              "config/compatibility.yaml and say why. Leaving a promise "
              "unkept is the one option that is not acceptable.")
        return 1 if args.strict else 0

    print("every core and extension capability is mentioned in the lab content.")
    print("This is a floor, not a quality bar - it proves presence, not depth.")
    _report_executable_coverage(caps)
    return 0


def _report_executable_coverage(caps: list[dict]) -> None:
    """Print the narrower "runnable in a notebook" figure alongside the floor.

    Never fails the build. Its job is to stop the wider number being quoted as
    if it meant hands-on coverage.
    """
    nb = _notebook_corpus()
    if not nb:
        return

    buckets: dict[str, list[tuple[str, bool]]] = {}
    for cap in caps:
        treatment = str(cap.get("workshop_treatment") or "unset")
        covered = any(re.search(re.escape(t), nb) for t in _terms(cap["capability"]))
        buckets.setdefault(treatment, []).append((cap["capability"], covered))

    total = len(caps)
    hits = sum(1 for rows in buckets.values() for _, c in rows if c)
    print("\nexecutable coverage - capabilities exercised in a notebook, not just described:\n")
    print("| Treatment | Total | In a notebook | Prose only |")
    print("| --- | ---: | ---: | ---: |")
    for treatment in sorted(buckets):
        rows = buckets[treatment]
        hit = sum(1 for _, c in rows if c)
        print(f"| {treatment} | {len(rows)} | {hit} | {len(rows) - hit} |")
    print(f"| **all** | **{total}** | **{hits}** | **{total - hits}** |")

    prose_only = sorted(
        cap for cap, covered in buckets.get("core", []) if not covered
    )
    if prose_only:
        print(f"\ncore capabilities documented but not exercised in any notebook "
              f"({len(prose_only)}):")
        for cap in prose_only:
            print(f"  {cap}")
        print("\nThis is not automatically a defect. Procurement, regional and "
              "data-retention\nfacts are correctly taught as prose. It is a "
              "defect when something a learner\ncould run is only described.")


if __name__ == "__main__":
    sys.exit(main())

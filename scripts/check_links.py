"""Check every relative markdown link in the repository resolves to a real file.

CI runs lychee, which also checks external URLs over the network. That is the
right tool for link rot but it is slow, rate-limited by GitHub, and it fails for
reasons that have nothing to do with this repository. This script checks only
the links we actually control - relative paths and in-page anchors - so a broken
cross-reference is caught in under a second, offline, before it reaches CI.

REJECTED: relying on lychee alone. It is the CI gate, but a contributor editing
docs on a plane gets no feedback until push, and by then the broken link is in
the history.

REJECTED: also validating external URLs here. That duplicates lychee, adds
network flakiness to a local check, and would make people start ignoring it.

Usage:
    python scripts/check_links.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]

# site/ holds Astro Starlight content whose relative links are web routes, not
# file paths; the site's own post-build test (site/tests/node) checks them.
SKIP_DIRS = {
    ".git", ".venv", ".artifacts", ".pytest_cache", ".ruff_cache",
    "node_modules", "__pycache__", "site",
}

# [text](target) but not ![image](target); targets with a scheme are external.
LINK_RE = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")

EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "tel:", "#")


def _slugify(heading: str) -> str:
    """Approximate GitHub's heading-to-anchor rule.

    GitHub lowercases, strips anything that is not a word character, space or
    hyphen, then replaces spaces with hyphens. This is an approximation: it does
    not reproduce GitHub's handling of duplicate headings or emoji. Anchor
    mismatches are therefore reported as warnings, not failures.
    """
    text = heading.strip().lstrip("#").strip()
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = text.replace("*", "").replace("_", "")
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"\s+", "-", text).strip("-")


def _anchors(path: Path) -> set[str]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return set()
    return {_slugify(ln) for ln in lines if ln.startswith("#")}


def main() -> int:
    md_files = [
        p for p in ROOT.rglob("*.md")
        if not any(part in SKIP_DIRS for part in p.parts)
    ]

    broken: list[str] = []
    anchor_warnings: list[str] = []
    checked = 0

    for md in md_files:
        rel_md = md.relative_to(ROOT)
        try:
            text = md.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        for target in LINK_RE.findall(text):
            if target.startswith(EXTERNAL_PREFIXES):
                continue
            checked += 1

            path_part, _, anchor = target.partition("#")
            if not path_part:
                continue

            resolved = (md.parent / unquote(path_part)).resolve()
            if not resolved.exists():
                broken.append(f"{rel_md}: {target}")
                continue

            if anchor and resolved.is_file() and resolved.suffix == ".md":
                if _slugify(anchor) not in _anchors(resolved):
                    anchor_warnings.append(f"{rel_md}: {target}")

    print(f"checked {checked} relative links across {len(md_files)} markdown files")

    if anchor_warnings:
        print(f"\n{len(anchor_warnings)} anchor(s) not found (approximate check, verify by hand):")
        for w in anchor_warnings:
            print(f"  {w}")

    if broken:
        print(f"\n{len(broken)} BROKEN link(s):")
        for b in broken:
            print(f"  {b}")
        return 1

    print("no broken relative links")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Contracts for the workshop path a first-time attendee follows."""

from __future__ import annotations

import json
import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

REPO = Path(__file__).resolve().parents[2]
CATALOG = REPO / "config" / "lab-catalog.yaml"
DURATION = re.compile(r"\*\*Duration\*\*\s+(\d+)\s+minutes?\b")
LEGACY_FOUNDRY_PATH = re.compile(
    r"09-foundry-agent-service/(?:01|02|03)(?:/|(?=[`'\"\s),.;:]|$))"
)

DEEP_DIVE_FOLDERS = {
    "docs/01-models-and-hosting.md": "01-messages-api",
    "docs/02-messages-api.md": "01-messages-api",
    "docs/03-prompting-and-context.md": "02-prompting-and-context",
    "docs/04-structured-outputs.md": "03-structured-outputs",
    "docs/05-documents-and-citations.md": "04-documents-and-citations",
    "docs/06-model-behaviour.md": "05-model-behaviour",
    "docs/07-tool-use.md": "06-tool-use",
    "docs/08-safety-and-evaluation.md": "07-safety-and-evaluation",
    "docs/09-agent-sdk.md": "08-claude-agent-sdk",
    "docs/10-foundry-agent-service.md": "09-foundry-agent-service",
}


def built_labs() -> list[dict[str, Any]]:
    data = yaml.safe_load(CATALOG.read_text(encoding="utf-8"))
    return [
        lab
        for lab in data["labs"]
        if lab.get("state") == "built" and lab.get("notebooks")
    ]


def published_notebooks() -> list[Path]:
    return [
        REPO / lab["path"] / name
        for lab in built_labs()
        for name in lab["notebooks"]
    ]


def notebook_markdown(path: Path) -> str:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    return "\n".join(
        "".join(cell.get("source", []))
        for cell in notebook.get("cells", [])
        if cell.get("cell_type") == "markdown"
    )


def test_catalogue_durations_equal_published_notebook_headers() -> None:
    """Folder totals must equal the durations attendees see in each notebook."""
    problems: list[str] = []
    for lab in built_labs():
        durations: list[int] = []
        for name in lab["notebooks"]:
            path = REPO / lab["path"] / name
            matches = DURATION.findall(notebook_markdown(path))
            if len(matches) != 1:
                problems.append(
                    f"{path.relative_to(REPO)} has {len(matches)} duration headers"
                )
                continue
            durations.append(int(matches[0]))

        declared = int(lab["duration_min"])
        if len(durations) == len(lab["notebooks"]) and sum(durations) != declared:
            problems.append(
                f"module {lab['id']} declares {declared} minutes but its notebooks "
                f"total {sum(durations)}"
            )

    assert not problems, "catalogue/notebook timing drift:\n  " + "\n  ".join(problems)


def test_overview_folder_timings_equal_catalogue_totals() -> None:
    """The attendee overview must not publish a second, stale set of timings."""
    expected: dict[str, int] = defaultdict(int)
    for lab in built_labs():
        expected[str(lab["path"]).rstrip("/")] += int(lab["duration_min"])

    lines = (REPO / "docs" / "README.md").read_text(encoding="utf-8").splitlines()
    problems: list[str] = []
    for folder, total in expected.items():
        matching = [
            line
            for line in lines
            if f"`{folder}/`" in line and re.search(r"\b\d+\s+min\b", line)
        ]
        if len(matching) != 1:
            problems.append(
                f"docs/README.md has {len(matching)} timing rows for {folder}/"
            )
            continue
        minutes = re.findall(r"\b(\d+)\s+min\b", matching[0])
        if len(minutes) != 1 or int(minutes[0]) != total:
            found = minutes[0] if len(minutes) == 1 else "unparseable"
            problems.append(f"{folder}/ publishes {found} min; catalogue totals {total}")

    assert not problems, "overview/catalogue timing drift:\n  " + "\n  ".join(problems)


def test_every_notebook_ends_with_generated_continuation() -> None:
    notebooks = published_notebooks()
    assert notebooks, "the published attendee path has no notebooks"
    numbers = [int(path.stem.split("-", 1)[0]) for path in notebooks]
    assert numbers == list(range(1, len(notebooks) + 1)), (
        "published notebooks must have one global, gap-free number sequence"
    )

    problems: list[str] = []
    for index, path in enumerate(notebooks):
        notebook = json.loads(path.read_text(encoding="utf-8"))
        last = notebook["cells"][-1]
        text = "".join(last.get("source", []))
        rel = path.relative_to(REPO)

        if last.get("cell_type") != "markdown":
            problems.append(f"{rel}: last cell is not markdown")
            continue
        if not text.startswith(
            "<!-- Generated from the global notebook order by build_notebooks.py. -->"
        ):
            problems.append(f"{rel}: last cell is not generated navigation")
            continue

        if index + 1 < len(notebooks):
            next_path = notebooks[index + 1]
            expected = os.path.relpath(next_path, start=path.parent).replace("\\", "/")
            if f"]({expected})" not in text or "## Continue" not in text:
                problems.append(f"{rel}: does not link to {expected}")
        elif (
            "## Finish and clean up" not in text
            or "docs/delivery/cleanup.md" not in text
            or f"all {len(notebooks)} notebooks" not in text
        ):
            problems.append(f"{rel}: final cell does not point to cleanup ownership")

    assert not problems, "broken notebook continuation path:\n  " + "\n  ".join(problems)


def test_deep_dive_headers_link_to_the_matching_notebook_folder() -> None:
    problems: list[str] = []
    for relative, folder in DEEP_DIVE_FOLDERS.items():
        path = REPO / relative
        header = "\n".join(path.read_text(encoding="utf-8").splitlines()[:8])
        expected = f"../{folder}/README.md"
        if expected not in header:
            problems.append(f"{relative}: expected {expected}")

    assert not problems, "deep-dive header points at the wrong labs:\n  " + "\n  ".join(
        problems
    )


def test_attendee_content_has_no_retired_foundry_subfolder_paths() -> None:
    """The flattened Foundry track has no numbered 01/02/03 subdirectories."""
    markdown = [REPO / "README.md"]
    markdown.extend(
        path
        for path in REPO.rglob("*.md")
        if "planning" not in path.parts
        and path.name != "CHANGELOG.md"
        and not set(path.parts) & {".venv", ".artifacts", ".archive", ".git"}
    )

    problems: list[str] = []
    for path in sorted(set(markdown)):
        for match in LEGACY_FOUNDRY_PATH.finditer(path.read_text(encoding="utf-8")):
            problems.append(f"{path.relative_to(REPO)}: {match.group(0)}")
    for path in published_notebooks():
        for match in LEGACY_FOUNDRY_PATH.finditer(notebook_markdown(path)):
            problems.append(f"{path.relative_to(REPO)}: {match.group(0)}")

    assert not problems, "retired Foundry Agent Service paths remain:\n  " + "\n  ".join(
        problems
    )


def test_docs_do_not_claim_notebook_36_deploys_by_default() -> None:
    """Deployment is an explicit facilitator prerequisite, not a notebook side effect."""
    paths = [
        REPO / "README.md",
        REPO / "docs" / "README.md",
        REPO / "docs" / "09-agent-sdk.md",
        REPO / "docs" / "10-foundry-agent-service.md",
        REPO / "docs" / "take-home.md",
        REPO / "docs" / "delivery" / "cleanup.md",
    ]
    forbidden = re.compile(
        r"notebook 36 (?:deploys|provisions|creates|leaves)\b",
        flags=re.IGNORECASE,
    )
    problems = [
        f"{path.relative_to(REPO)}: {match.group(0)}"
        for path in paths
        for match in forbidden.finditer(path.read_text(encoding="utf-8"))
    ]
    assert not problems, "notebook 36 deployment side effect is misdocumented:\n  " + "\n  ".join(
        problems
    )

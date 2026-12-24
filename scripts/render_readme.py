"""Refresh the marked sections of the root, docs and notebook folder READMEs.

The catalogue supplies the built modules, teaching order and durations. Notebook
headings supply the titles. Setup has its own README and no numbered notebook.

Usage::

    python scripts/render_readme.py
    python scripts/render_readme.py --check   # exit 1 if README is stale
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

if __package__:
    from . import check_coverage
    from .workshop_catalog import built_labs, load_catalog
else:
    import check_coverage
    from workshop_catalog import built_labs, load_catalog

REPO_ROOT = Path(__file__).resolve().parents[1]
README = REPO_ROOT / "README.md"
CATALOG = REPO_ROOT / "config" / "lab-catalog.yaml"

BEGIN_PATH = "<!-- BEGIN GENERATED: learning-path -->"
END_PATH = "<!-- END GENERATED: learning-path -->"
BEGIN_STRUCT = "<!-- BEGIN GENERATED: structure -->"
END_STRUCT = "<!-- END GENERATED: structure -->"
BEGIN_TRACK = "<!-- BEGIN GENERATED: track-index -->"
END_TRACK = "<!-- END GENERATED: track-index -->"


def _esc(text: object) -> str:
    return str(text).replace("|", "\\|").strip()


def notebook_title(path: Path) -> str:
    """Read a notebook's own H1 so the table cannot drift from the file."""
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return path.stem
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "markdown":
            continue
        for line in "".join(cell.get("source", [])).splitlines():
            m = re.match(r"^#\s+(.+)$", line.strip())
            if m:
                return re.sub(r"^\d+\s*-\s*", "", m.group(1)).strip()
    return path.stem


def _notebook_count(count: int) -> str:
    return f"{count} notebook" if count == 1 else f"{count} notebooks"


def _topic(text: str) -> str:
    """Use the catalogue's opening topic sentence, not trailing release notes."""
    return re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]


def render_learning_path(labs: dict[str, dict], catalog: dict) -> str:
    lines = [BEGIN_PATH,
             "<!-- Regenerate with: python scripts/render_readme.py",
             "     Source: config/lab-catalog.yaml + each notebook's own H1 -->",
             ""]
    grand_nb = 0
    grand_min = 0

    for phase in catalog["phases"]:
        phase_title, phase_intro, ids = phase["title"], phase["intro"], phase["modules"]
        present = [labs[i] for i in ids if i in labs]
        if not present:
            continue
        nb_count = sum(len(lab.get("notebooks") or []) for lab in present)
        minutes = sum(int(lab.get("duration_min") or 0) for lab in present)
        grand_nb += nb_count
        grand_min += minutes

        lines.append(f"### {phase_title}")
        lines.append("")
        lines.append(f"{_topic(phase_intro)} {_notebook_count(nb_count)}, about {_hours(minutes)}.")
        lines.append("")
        lines.append("| Notebook | What you build | Example scenario |")
        lines.append("| --- | --- | --- |")
        for lab in present:
            names = lab.get("notebooks") or []
            scenario = _esc(lab.get("fsi_scenario", "-"))
            for name in names:
                nb = REPO_ROOT / lab["path"] / name
                # Every notebook in a module shares the module's scenario.
                # Printing it only on the first row left most of the column
                # blank, which reads as missing data rather than as grouping.
                lines.append(
                    f"| [`{name}`]({lab['path']}{name}) | "
                    f"{_esc(notebook_title(nb))} | {scenario} |")
        lines.append("")

    setup_min = next((lab["duration_min"] for lab in catalog["labs"] if lab["id"] == "00"), 0)
    setup = f", plus {_hours(setup_min)} of setup" if setup_min else ""
    lines.append(f"**Total: {_notebook_count(grand_nb)}, about {_hours(grand_min)} of "
                 f"facilitated hands-on time**{setup}. Choose a subset for a shorter session.")
    lines.append("")
    lines.append(END_PATH)
    return "\n".join(lines)


def _hours(minutes: int) -> str:
    if minutes < 90:
        return f"{minutes} minutes"
    h = minutes / 60
    return f"{h:.1f}".rstrip("0").rstrip(".") + " hours"


def render_structure(labs: dict[str, dict], catalog: dict) -> str:
    """Draw the tree from the catalogue so a moved folder cannot go unnoticed."""
    counts: dict[str, int] = {}
    for lab in labs.values():
        counts[lab["path"]] = counts.get(lab["path"], 0) + len(
            lab.get("notebooks") or []
        )
    matrix = yaml.safe_load((REPO_ROOT / "config/compatibility.yaml").read_text(encoding="utf-8"))
    deep_dives = len(matrix["meta"]["areas"])
    folders = catalog["folders"]
    notebook_numbers = [int(Path(name).stem.split("-", 1)[0])
                        for lab in labs.values() for name in lab["notebooks"]]

    def row(name: str, desc: str, prefix: str = "|-- ") -> str:
        return f"{prefix}{name.ljust(width - len(prefix))}{desc}".rstrip()

    # Pad to the longest entry so a future folder rename cannot silently
    # break the column alignment of the tree.
    width = max(len(p) for p in counts) + len("|-- ") + 1
    width = max(width, len("|   `-- ") + len("compatibility.md") + 1)

    folder_lines = [
        row("00-setup/", "Environment, auth and the preflight check"),
    ]
    for path in sorted(counts):
        n = counts[path]
        folder_lines.append(row(path, f"{n} notebooks - {folders[path]['blurb']}"))

    lines = [BEGIN_STRUCT,
             "<!-- Regenerate with: python scripts/render_readme.py -->",
             "",
             "```text",
             ".",
             *folder_lines,
             row("docs/", ""),
             row("README.md", "Concept index and lab selection", "|   |-- "),
             row(f"01..{deep_dives:02d}-*.md",
                 f"{deep_dives} capability deep dives", "|   |-- "),
             row("compatibility.md",
                 "What works, what does not, and how we know", "|   |-- "),
             row("governance/",
                 "Residency, data handling, responsible AI, threat model",
                 "|   |-- "),
             row("facilitator/", "Running this as a workshop", "|   |-- "),
             row("delivery/", "Cost model, cleanup, lab tenant setup",
                 "|   `-- "),
             row("site/", "Browser challenge, workshop guide, board and report"),
             row("src/fsi_workshop/", "Local challenge and shared notebook helpers"),
             row("data/", "Synthetic example datasets and JSON schemas"),
             row("config/", "Capability matrix, lab catalogue, known issues"),
             row("notebooks_src/", "Notebook sources - edit these, not the .ipynb"),
             row("scripts/", "Build, render and validation tooling"),
             row("tests/", "Contract tests that keep docs and source aligned", "`-- "),
             "```",
             "",
             f"[Setup 00](00-setup/README.md) is separate. The {len(counts)} lab folders share one "
             f"notebook sequence, `{min(notebook_numbers):02d}` to `{max(notebook_numbers):02d}`. "
             "Use the [concept index](docs/README.md) to find related labs across folders.",
             "",
             "**Which SDK does each folder use?**",
             "",
             "| Folder | SDK | Runs where |",
             "| --- | --- | --- |",
             *[f"| `{p}` | `{folders[p]['sdk']}` | {folders[p]['runs_where']} |"
               for p in sorted(counts)],
             "",
             "The [Claude Agent SDK](08-claude-agent-sdk/README.md) runs the Claude Code harness "
             "locally in native Foundry mode (`CLAUDE_CODE_USE_FOUNDRY=1`). It uses Entra ID "
             "and exactly one inference locator: `ANTHROPIC_FOUNDRY_RESOURCE` or "
             "`ANTHROPIC_FOUNDRY_BASE_URL`.",
             "",
             "[Foundry Agent Service](09-foundry-agent-service/README.md) uses the project endpoint. "
             "Before provisioning, assign a [cleanup owner](docs/delivery/cleanup.md) across labs. "
             "Registered agents, toolboxes, Search resources and role assignments can persist "
             "after a notebook ends. Retain evidence and check dependencies before manual removal.",
             "",
             END_STRUCT]
    return "\n".join(lines)


def render_track_index(labs: dict[str, dict], track: str) -> str:
    """Build the notebook table for one track README."""
    lines = [BEGIN_TRACK,
             "<!-- Regenerate with: python scripts/render_readme.py",
             "     Source: config/lab-catalog.yaml + each notebook's own H1 -->",
             ""]
    total_nb = 0
    total_min = 0

    for lab in labs.values():
        if lab["path"] != track:
            continue
        names = lab.get("notebooks") or []
        total_nb += len(names)
        total_min += int(lab.get("duration_min") or 0)
        doc = lab.get("concept_doc")
        concept = f" - concept: [{Path(doc).name}](../{doc})" if doc else ""

        lines.append(f"**{_esc(lab['title'])}** - {_notebook_count(len(names))}, "
                     f"{lab.get('duration_min', '?')} min. "
                     f"Example scenario: {_esc(lab.get('fsi_scenario', '-'))}"
                     f"{concept}")
        lines.append("")
        lines.append("| Notebook | What it covers |")
        lines.append("| --- | --- |")
        for name in names:
            nb = REPO_ROOT / lab["path"] / name
            lines.append(f"| [`{name}`]({name}) | "
                         f"{_esc(notebook_title(nb))} |")
        lines.append("")

    lines.append(f"**{_notebook_count(total_nb)}, about {_hours(total_min)}.**")
    lines.append("")
    lines.append(END_TRACK)
    return "\n".join(lines)


def begin_marker(name: str) -> str:
    return f"<!-- BEGIN GENERATED: {name} -->"


def end_marker(name: str) -> str:
    return f"<!-- END GENERATED: {name} -->"


def render_completeness(catalog: dict, matrix: dict) -> str:
    """The coverage gate and README use the same definition of exercised."""
    capabilities = matrix["capabilities"]
    corpus = check_coverage._notebook_corpus()
    exercised = sum(any(term in corpus for term in check_coverage._terms(row["capability"]))
                    for row in capabilities)
    # Re-homed and covered legacy IDs are references, not extra deliverables.
    modules = [lab for lab in catalog["labs"]
               if not (lab.get("planned_in") or lab.get("covered_by"))]
    legacy = len(catalog["labs"]) - len(modules)
    built = sum(lab.get("state") == "built" for lab in modules)
    module_label = ("Modules built, including setup" if any(lab.get("id") == "00" for lab in modules)
                    else "Modules built, with notebooks you can run")
    probed = sum(row.get("verification_method") == "probed" for row in capabilities)
    total = len(capabilities)
    return "\n".join([
        begin_marker("completeness"),
        "| | Count |",
        "| --- | ---: |",
        f"| Capabilities documented in the matrix | {total} of {total} |",
        f"| Capabilities exercised in a runnable notebook | {exercised} of {total} |",
        f"| {module_label} | {built} of {len(modules)} |",
        f"| Modules specified but not yet built | {len(modules) - built} |",
        f"| Legacy module IDs re-homed or covered elsewhere | {legacy} |",
        f"| Matrix rows verified by a live probe rather than by reading docs | {probed} |",
        end_marker("completeness"),
    ])


def render_known_issues(register: dict) -> str:
    issues = register["issues"]
    blocking = sum(issue.get("severity") == "blocking" for issue in issues)
    verb = "is" if blocking == 1 else "are"
    return "\n".join([
        begin_marker("known-issues"),
        "Before delivery, check the [known issues](config/known-issues.yaml) for your labs.",
        f"**{blocking} of the {len(issues)} entries {verb} currently `blocking`** in that register.",
        "Review the workarounds and expiry dates alongside the [dated rehearsal results](docs/delivery/customer-rehearsal.md).",
        end_marker("known-issues"),
    ])


def render_folder_times(catalog: dict, group: str) -> str:
    """Render overview rows using folder prose and built module timing data."""
    name = f"folder-times-{group}"
    if group == "core":
        header = ["| Folder | Title | Example scenario | Notebooks | Time |",
                  "| --- | --- | --- | ---: | ---: |"]
    elif group == "agents":
        header = ["| Folder | Notebooks | What you get |", "| --- | --- | --- |"]
    else:
        raise ValueError(f"unknown folder table layout: {group}")
    lines = [begin_marker(name), *header]
    for folder, metadata in catalog["folders"].items():
        overview = metadata["overview"]
        if overview["group"] != group:
            continue
        labs = [lab for lab in built_labs(catalog) if lab["path"] == folder]
        if not labs:
            continue
        notebooks = [name for lab in labs for name in lab["notebooks"]]
        minutes = sum(lab["duration_min"] for lab in labs)
        link = f"[`{folder}`](../{folder}README.md)"
        if group == "core":
            lines.append(f"| {link} | {_esc(overview['title'])} | {_esc(overview['scenario'])} | "
                         f"{len(notebooks)} | {minutes} min |")
        else:
            numbers = [int(Path(notebook).stem.split("-", 1)[0]) for notebook in notebooks]
            interval = str(numbers[0]) if len(numbers) == 1 else f"{numbers[0]} to {numbers[-1]}"
            lines.append(f"| {link} | {interval} ({_notebook_count(len(notebooks))}, {minutes} min) | "
                         f"{_esc(_topic(overview['description']))} |")
    lines.append(end_marker(name))
    return "\n".join(lines)


def apply(text: str, block: str, begin: str, end: str,
          where: str = "README.md") -> str:
    if begin not in text or end not in text:
        raise SystemExit(f"{where} is missing the {begin} / {end} markers.")
    pattern = re.compile(re.escape(begin) + r".*?" + re.escape(end), re.DOTALL)
    return pattern.sub(lambda _: block, text, count=1)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="do not write; exit 1 if README.md is stale")
    args = ap.parse_args(argv)

    catalog = load_catalog(REPO_ROOT)
    labs = {lab["id"]: lab for lab in built_labs(catalog)}

    targets: list[tuple[Path, str, str]] = []

    current = README.read_text(encoding="utf-8")
    updated = apply(current, render_structure(labs, catalog), BEGIN_STRUCT, END_STRUCT)
    updated = apply(updated, render_learning_path(labs, catalog), BEGIN_PATH, END_PATH)
    matrix = yaml.safe_load((REPO_ROOT / "config/compatibility.yaml").read_text(encoding="utf-8"))
    issues = yaml.safe_load((REPO_ROOT / "config/known-issues.yaml").read_text(encoding="utf-8"))
    for name, block in (
        ("completeness", render_completeness(catalog, matrix)),
        ("known-issues", render_known_issues(issues)),
    ):
        updated = apply(updated, block, begin_marker(name), end_marker(name))
    targets.append((README, current, updated))

    overview = REPO_ROOT / "docs/README.md"
    current = overview.read_text(encoding="utf-8")
    updated = current
    for group in ("core", "agents"):
        name = f"folder-times-{group}"
        updated = apply(updated, render_folder_times(catalog, group),
                        begin_marker(name), end_marker(name), where="docs/README.md")
    targets.append((overview, current, updated))

    for track in sorted({lab["path"] for lab in labs.values()}):
        path = REPO_ROOT / track / "README.md"
        if not path.exists():
            raise SystemExit(f"missing folder README: {track}README.md")
        cur = path.read_text(encoding="utf-8")
        upd = apply(cur, render_track_index(labs, track), BEGIN_TRACK,
                    END_TRACK, where=f"{track}README.md")
        targets.append((path, cur, upd))

    stale = [p for p, cur, upd in targets if cur != upd]

    if args.check:
        if stale:
            for p in stale:
                print(f"{p.relative_to(REPO_ROOT)} is stale.")
            print("Run: python scripts/render_readme.py")
            return 1
        print(f"{len(targets)} README file(s) up to date.")
        return 0

    for path, cur, upd in targets:
        if cur != upd:
            path.write_text(upd, encoding="utf-8", newline="\n")
            print(f"{path.relative_to(REPO_ROOT)} updated.")
    if not stale:
        print("All README files already up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

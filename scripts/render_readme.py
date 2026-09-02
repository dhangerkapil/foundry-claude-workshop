"""Generate the navigation tables in README.md from the lab catalogue.

The README is the only page most attendees will read, so its module list has to
match what is actually on disk. Hand-maintaining a 36-row table next to a
36-file directory guarantees drift: someone renames a notebook, the README
keeps pointing at the old name, and the first thing a learner experiences is a
404. Two marker blocks are rendered here instead.

REJECTED: generating the whole README, because the prose around these tables
carries judgement - what the workshop refuses to do, what is still missing in
Foundry - and that is not derivable from a catalogue.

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

REPO_ROOT = Path(__file__).resolve().parents[1]
README = REPO_ROOT / "README.md"
CATALOG = REPO_ROOT / "config" / "lab-catalog.yaml"

BEGIN_PATH = "<!-- BEGIN GENERATED: learning-path -->"
END_PATH = "<!-- END GENERATED: learning-path -->"
BEGIN_STRUCT = "<!-- BEGIN GENERATED: structure -->"
END_STRUCT = "<!-- END GENERATED: structure -->"
BEGIN_TRACK = "<!-- BEGIN GENERATED: track-index -->"
END_TRACK = "<!-- END GENERATED: track-index -->"

# Track directory -> the concept doc that explains each module in it.
AREA_DOC = {
    "01": "01-models-and-hosting.md",
    "02": "02-messages-api.md",
    "03": "03-prompting-and-context.md",
    "04": "04-structured-outputs.md",
    "05": "05-documents-and-citations.md",
    "06": "06-model-behaviour.md",
    "07": "07-tool-use.md",
    "08": "08-safety-and-evaluation.md",
    "13": "09-agent-sdk.md",
    "22": "10-foundry-agent-service.md",
    "23": "10-foundry-agent-service.md",
    "24": "10-foundry-agent-service.md",
}

# Teaching order. The Agent SDK modules are part of the Claude story, not a
# separate track, so they sit at the end of the same numbered sequence.
MODULE_ORDER = ["01", "02", "03", "04", "05", "06", "07", "08", "13",
                "22", "23", "24"]

# One line per notebook folder, for the tree in the README. Keyed by the
# catalogue `path` so a folder rename fails loudly here rather than silently
# rendering a blank description.
FOLDER_BLURB = {
    "01-messages-api/": "what you are running, and how to call it",
    "02-prompting-and-context/": "prompt contracts, caching order, long context",
    "03-structured-outputs/": "JSON you can hand to a downstream system",
    "04-documents-and-citations/": "images, PDFs and native citations",
    "05-model-behaviour/": "thinking, streaming, caching, token limits",
    "06-tool-use/": "tool loops with a human approval gate",
    "07-safety-and-evaluation/": "injection, PII, grounding, refusals",
    "08-claude-agent-sdk/": "the Claude Code harness as a library",
    "09-foundry-agent-service/": "agents registered inside Foundry",
}

FOLDER_SDK = {
    "01-messages-api/": "anthropic",
    "02-prompting-and-context/": "anthropic",
    "03-structured-outputs/": "anthropic",
    "04-documents-and-citations/": "anthropic",
    "05-model-behaviour/": "anthropic",
    "06-tool-use/": "anthropic",
    "07-safety-and-evaluation/": "anthropic",
    "08-claude-agent-sdk/": "claude-agent-sdk",
    "09-foundry-agent-service/": "azure-ai-projects",
}

_LOCAL = "Your machine, against the Foundry inference endpoint"
FOLDER_WHERE = {
    p: (_LOCAL if sdk == "anthropic"
        else "Your machine, but through the Claude Code harness"
        if sdk == "claude-agent-sdk"
        else "**Inside Foundry** - persistent resources; usage-based charges")
    for p, sdk in FOLDER_SDK.items()
}

PHASES: list[tuple[str, str, list[str]]] = [
    ("Phase 1 - Ground yourself",
     "What you are actually running, and how to talk to it.",
     ["01", "02"]),
    ("Phase 2 - Control the output",
     "Make Claude produce something a downstream system can consume.",
     ["03", "04"]),
    ("Phase 3 - Feed it real documents",
     "Vision, PDFs and citations, plus the behaviour and cost controls.",
     ["05", "06"]),
    ("Phase 4 - Give it tools and test it",
     "Tool loops with a human gate, then adversarial testing.",
     ["07", "08"]),
    ("Phase 5 - Build agents",
     "The Claude Agent SDK, then agents registered in Foundry itself.",
     ["13", "22", "23", "24"]),
]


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


def render_learning_path(labs: dict[str, dict]) -> str:
    lines = [BEGIN_PATH,
             "<!-- Regenerate with: python scripts/render_readme.py",
             "     Source: config/lab-catalog.yaml + each notebook's own H1 -->",
             ""]
    grand_nb = 0
    grand_min = 0

    for phase_title, phase_intro, ids in PHASES:
        present = [labs[i] for i in ids if i in labs]
        if not present:
            continue
        nb_count = sum(len(lab.get("notebooks") or []) for lab in present)
        minutes = sum(int(lab.get("duration_min") or 0) for lab in present)
        grand_nb += nb_count
        grand_min += minutes

        lines.append(f"### {phase_title}")
        lines.append("")
        lines.append(f"{phase_intro} {nb_count} notebooks, about "
                     f"{_hours(minutes)}.")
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

    lines.append(f"**Total: {grand_nb} notebooks, about {_hours(grand_min)} of "
                 "facilitated hands-on time**, plus 30 minutes of setup. That is "
                 "a two-day workshop, or a self-paced month of lunchtimes.")
    lines.append("")
    lines.append(END_PATH)
    return "\n".join(lines)


def _hours(minutes: int) -> str:
    if minutes < 90:
        return f"{minutes} minutes"
    h = minutes / 60
    return f"{h:.1f}".rstrip("0").rstrip(".") + " hours"


def render_structure(labs: dict[str, dict]) -> str:
    """Draw the tree from the catalogue so a moved folder cannot go unnoticed."""
    counts: dict[str, int] = {}
    for i in MODULE_ORDER:
        lab = labs.get(i)
        if not lab:
            continue
        counts[lab["path"]] = counts.get(lab["path"], 0) + len(
            lab.get("notebooks") or []
        )
    deep_dives = len(list((REPO_ROOT / "docs").glob("[0-9][0-9]-*.md")))

    def row(name: str, desc: str, prefix: str = "|-- ") -> str:
        return f"{prefix}{name.ljust(width - len(prefix))}{desc}".rstrip()

    # Pad to the longest entry so a future folder rename cannot silently
    # break the column alignment of the tree.
    width = max(len(p) for p in counts) + len("|-- ") + 1
    width = max(width, len("|   `-- ") + len("compatibility.md") + 1)

    folders = [
        row("00-setup/", "Environment, auth and the preflight check"),
    ]
    for path in sorted(counts):
        n = counts[path]
        folders.append(row(path, f"{n} notebooks - {FOLDER_BLURB[path]}"))

    lines = [BEGIN_STRUCT,
             "<!-- Regenerate with: python scripts/render_readme.py -->",
             "",
             "```",
             ".",
             *folders,
             row("docs/", ""),
             row("README.md", "Concept index - read before you run", "|   |-- "),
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
             row("src/fsi_workshop/", "Shared helpers every notebook imports"),
             row("data/", "Synthetic example datasets and JSON schemas"),
             row("config/", "Capability matrix, lab catalogue, known issues"),
             row("notebooks_src/", "Notebook sources - edit these, not the .ipynb"),
             row("scripts/", "Build, render and validation tooling"),
             row("tests/", "Contract tests that keep docs and source aligned", "`-- "),
             "```",
             "",
             "One notebook folder per capability, named after the deep dive that "
             "explains it, so `docs/04-structured-outputs.md` and "
             "`03-structured-outputs/` are the same subject. Notebooks are "
             "numbered `01` to `36` across the whole repository, so the number "
             "alone tells you the running order.",
             "",
             "**Which SDK does each folder use?**",
             "",
             "| Folder | SDK | Runs where |",
             "| --- | --- | --- |",
             *[f"| `{p}` | `{FOLDER_SDK[p]}` | {FOLDER_WHERE[p]} |"
               for p in sorted(counts)],
             "",
             "The Claude Agent SDK and Foundry Agent Service are separated "
             "because they are genuinely different surfaces, not different "
             "topics. `08-claude-agent-sdk/` still points "
             "`ANTHROPIC_BASE_URL` at the same inference endpoint the first "
             "seven folders use - it is a harness on your laptop. "
             "`09-foundry-agent-service/` calls the Foundry *project* endpoint "
             "instead, and leaves persistent agent resources behind. Hosted "
             "compute is charged only during active sessions, including its "
             "warm timeout, and then deprovisions; Code Interpreter has "
             "separate session billing. It is the only folder with a cleanup "
             "ownership obligation: see "
             "[docs/delivery/cleanup.md](docs/delivery/cleanup.md).",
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

    for lid in MODULE_ORDER:
        lab = labs.get(lid)
        if not lab or lab["path"] != track:
            continue
        names = lab.get("notebooks") or []
        total_nb += len(names)
        total_min += int(lab.get("duration_min") or 0)
        doc = AREA_DOC.get(lid)
        concept = f" - concept: [{doc}](../docs/{doc})" if doc else ""

        plural = "notebook" if len(names) == 1 else "notebooks"
        lines.append(f"**{_esc(lab['title'])}** - {len(names)} {plural}, "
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

    lines.append(f"**{total_nb} notebooks, about {_hours(total_min)}.**")
    lines.append("")
    lines.append(END_TRACK)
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

    catalog = yaml.safe_load(CATALOG.read_text(encoding="utf-8"))
    labs = {lab["id"]: lab for lab in catalog["labs"]
            if lab.get("state") == "built" and lab.get("notebooks")}

    targets: list[tuple[Path, str, str]] = []

    current = README.read_text(encoding="utf-8")
    updated = apply(current, render_structure(labs), BEGIN_STRUCT, END_STRUCT)
    updated = apply(updated, render_learning_path(labs), BEGIN_PATH, END_PATH)
    targets.append((README, current, updated))

    for track in sorted(FOLDER_SDK):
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
            path.write_text(upd, encoding="utf-8")
            print(f"{path.relative_to(REPO_ROOT)} updated.")
    if not stale:
        print("All README files already up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

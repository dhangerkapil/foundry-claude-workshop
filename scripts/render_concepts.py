"""Render per-area capability tables into the concept documents.

`docs/` teaches Claude on Microsoft Foundry area by area. Each concept
document is mostly human-written prose - what the capability is, why a delivery team
would reach for it, what to watch out for - but every one of them also needs to
state which capabilities it covers and whether they actually work on each
hosting type. That part is a fact, it lives in `config/compatibility.yaml`, and
a human retyping it is a human introducing drift.

So the prose is written by hand and the tables are generated between markers::

    <!-- BEGIN GENERATED: capability-table -->
    ... regenerated content, never hand-edited ...
    <!-- END GENERATED: capability-table -->

    <!-- BEGIN GENERATED: notebooks -->
    ... the notebooks that exercise this area ...
    <!-- END GENERATED: notebooks -->

The notebook block answers the question this whole layer exists to answer -
"how do I actually practise this?" - and it is generated for the same reason the
capability table is. Notebook titles and filenames change, labs move between
`designed` and `built`, and a hand-typed index goes stale silently. Titles are
read from each notebook's own first H1, so they cannot disagree with the file a
learner opens.

REJECTED: generating the whole concept document like `render_matrix.py` does,
because these documents are teaching material. Prose that explains why prompt
caching matters to a document-heavy workload cannot be derived from a YAML
row, and a template that tried would produce eleven documents that all read the
same and taught nothing.

REJECTED: leaving the tables hand-written and trusting review to catch drift,
because that is precisely the failure mode the compatibility matrix exists to
prevent. A concept document that says a capability is Native while the matrix
says Missing is worse than no concept document, because the learner has no
reason to distrust it.

Usage::

    python scripts\\render_concepts.py
    python scripts\\render_concepts.py --check   # exit 1 if any doc is stale
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE = REPO_ROOT / "config" / "compatibility.yaml"
LAB_CATALOG = REPO_ROOT / "config" / "lab-catalog.yaml"

BEGIN = "<!-- BEGIN GENERATED: capability-table -->"
END = "<!-- END GENERATED: capability-table -->"

BEGIN_NB = "<!-- BEGIN GENERATED: notebooks -->"
END_NB = "<!-- END GENERATED: notebooks -->"

STATUS_LABEL = {
    "native": "Native",
    "partial": "Partial",
    "custom": "Custom work",
    "missing": "Missing",
    "not_documented": "Not documented",
    "preview": "Preview",
    "conflict": "Conflicting sources",
}

TREATMENT_NOTE = {
    "core": "taught in the main path",
    "extension": "self-paced extension",
    "demo": "shown, not run by learners",
    "gated": "has a prerequisite or caveat",
    "excluded": "deliberately out of scope",
}


def _esc(text: object) -> str:
    s = "" if text is None else str(text)
    return s.replace("|", "\\|").replace("\n", " ").strip()


def _qualifier(row: dict) -> str:
    """Flatten the qualifier, which is a string or a per-hosting dict."""
    q = row.get("qualifier")
    if not q:
        return "-"
    if isinstance(q, str):
        return _esc(q)
    if isinstance(q, dict):
        if set(q) == {"both"}:
            return _esc(q["both"])
        parts = []
        labels = (("hosted_on_azure", "Azure"),
                  ("hosted_on_anthropic", "Anthropic"),
                  ("both", "Both"))
        for key, label in labels:
            if q.get(key):
                parts.append(f"**{label}:** {_esc(q[key])}")
        for key, val in q.items():
            if key not in {k for k, _ in labels}:
                parts.append(f"**{_esc(key)}:** {_esc(val)}")
        return " ".join(parts) if parts else "-"
    return _esc(q)


def render_table(area: dict, rows: list[dict]) -> str:
    """Build the generated block for one area."""
    lines: list[str] = []
    add = lines.append

    az = Counter(r["status"]["hosted_on_azure"] for r in rows)
    degraded = [
        r for r in rows
        if r["status"]["hosted_on_azure"] != r["status"]["hosted_on_anthropic"]
    ]

    add(BEGIN)
    add("<!-- Regenerate with: python scripts/render_concepts.py")
    add("     Source of truth: config/compatibility.yaml -->")
    add("")
    add(f"**{len(rows)} tracked capabilities in this area.**")
    add("")

    # Lead with the complete status distribution, not a selected subset.
    headline = []
    for key in ("native", "partial", "preview", "custom", "conflict",
                "not_documented", "missing"):
        if az.get(key):
            headline.append(f"{az[key]} {STATUS_LABEL[key].lower()}")
    add(f"On Hosted on Azure: {', '.join(headline)}.")
    if degraded:
        ids = ", ".join(f"`{r['capability']}`" for r in sorted(
            degraded, key=lambda r: r["capability"]))
        add("")
        add(f"{len(degraded)} of these behave differently depending on hosting "
            f"type: {ids}. If your design depends on one of them, confirm your "
            "hosting type first - see "
            "[Models and hosting](01-models-and-hosting.md).")
    add("")
    add("| Capability | Hosted on Azure | Hosted on Anthropic | Workshop | Notes |")
    add("| --- | --- | --- | --- | --- |")
    for r in sorted(rows, key=lambda r: r["capability"]):
        a = STATUS_LABEL.get(r["status"]["hosted_on_azure"], r["status"]["hosted_on_azure"])
        b = STATUS_LABEL.get(r["status"]["hosted_on_anthropic"], r["status"]["hosted_on_anthropic"])
        treatment = r.get("workshop_treatment", "-")
        note = TREATMENT_NOTE.get(treatment, "")
        cell = f"{treatment}<br>({note})" if note else treatment
        add(f"| `{r['capability']}` | {a} | {b} | {cell} | {_qualifier(r)} |")
    add("")
    add("Full evidence, source URLs and verification dates for every row: "
        "[the compatibility matrix](compatibility.md).")
    add("")
    add(END)
    return "\n".join(lines)


def notebook_title(path: Path) -> str:
    """Read a notebook's own first H1 so the index cannot disagree with the file."""
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return path.stem
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "markdown":
            continue
        for line in "".join(cell.get("source", [])).splitlines():
            m = re.match(r"^#\s+(.*\S)\s*$", line)
            if m:
                return m.group(1)
    return path.stem


def _strip_number(title: str) -> str:
    """Drop a leading notebook number so the table does not repeat it.

    The filename column already carries `22-client-tools.ipynb`; showing
    "22 - Client-side tools" beside it wastes the reader's attention.
    """
    return re.sub(r"^\d+\s*-\s*", "", title).strip()


def render_notebooks(area: dict, labs_by_id: dict[int, dict]) -> str:
    """Build the 'how to practise this' block for one area."""
    lines: list[str] = []
    add = lines.append

    add(BEGIN_NB)
    add("<!-- Regenerate with: python scripts/render_concepts.py")
    add("     Sources: config/lab-catalog.yaml + each notebook's own H1 -->")
    add("")

    lab_ids = area.get("labs") or []
    built = [labs_by_id[i] for i in lab_ids
             if i in labs_by_id and labs_by_id[i].get("state") == "built"]
    unbuilt = [i for i in lab_ids
               if i not in labs_by_id or labs_by_id[i].get("state") != "built"]

    if not built:
        ids = " and ".join(f"{i:02d}" for i in lab_ids)
        plural = len(lab_ids) > 1
        add(f"**No notebooks yet.** Module{'s' if plural else ''} {ids} "
            f"{'cover' if plural else 'covers'} this area but "
            f"{'are' if plural else 'is'} still `designed`, not `built` - see "
            "[the lab catalog](../config/lab-catalog.yaml). This document is "
            "the material that exists today; do not plan a delivery around a "
            "notebook that is not here.")
        add("")
        add(END_NB)
        return "\n".join(lines)

    total_nb = 0
    total_min = 0
    for lab in built:
        names = lab.get("notebooks") or []
        notebooks = [REPO_ROOT / lab["path"] / n for n in names]
        missing = [n for n, p in zip(names, notebooks, strict=True) if not p.exists()]
        if missing:
            raise SystemExit(
                f"lab {lab['id']} declares notebooks that do not exist: {missing}")
        total_nb += len(notebooks)
        total_min += int(lab.get("duration_min") or 0)

        add(f"**{_esc(lab['title'])}** - {lab.get('duration_min', '?')} min, "
            f"{len(notebooks)} notebook(s). "
            f"Example scenario: {_esc(lab.get('fsi_scenario', '-'))}.")
        add("")
        if not notebooks:
            add("_No notebooks for this module yet._")
            add("")
            continue
        add("| Notebook | What it covers |")
        add("| --- | --- |")
        for nb in notebooks:
            rel = f"../{lab['path']}{nb.name}"
            add(f"| [`{nb.name}`]({rel}) | {_esc(_strip_number(notebook_title(nb)))} |")
        add("")

    if unbuilt:
        ids = ", ".join(f"{i:02d}" for i in sorted(unbuilt))
        add(f"Also mapped to this area but not built: module {ids}.")
        add("")

    add(f"**Total: {total_nb} notebook(s), about {total_min} minutes.** Run them in order; "
        "each assumes the previous one's setup.")
    add("")
    add(END_NB)
    return "\n".join(lines)


def apply(text: str, block: str, path: Path,
          begin: str = BEGIN, end: str = END) -> str:
    """Replace a generated block in `text`, or fail loudly if it is absent."""
    if begin not in text or end not in text:
        raise SystemExit(
            f"{path.relative_to(REPO_ROOT)} has no {begin} markers. "
            f"Add:\n{begin}\n{end}"
        )
    head, _, rest = text.partition(begin)
    _, _, tail = rest.partition(end)
    return head + block + tail


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="do not write; exit 1 if any concept doc is stale")
    args = ap.parse_args(argv)

    data = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
    areas = data["meta"]["areas"]

    catalog = yaml.safe_load(LAB_CATALOG.read_text(encoding="utf-8"))
    lab_rows = catalog["labs"] if isinstance(catalog, dict) else catalog
    labs_by_id = {int(lab["id"]): lab for lab in lab_rows}

    by_area: dict[str, list[dict]] = defaultdict(list)
    for cap in data["capabilities"]:
        by_area[cap["area"]].append(cap)

    stale: list[str] = []
    written = 0
    for area in areas:
        rows = by_area.get(area["id"], [])
        if not rows:
            print(f"ERROR: area {area['id']} has no capabilities")
            return 1
        path = REPO_ROOT / area["doc"]
        if not path.exists():
            print(f"ERROR: missing concept doc {area['doc']}")
            return 1

        current = path.read_text(encoding="utf-8")
        updated = apply(current, render_table(area, rows), path)
        updated = apply(updated, render_notebooks(area, labs_by_id), path,
                        BEGIN_NB, END_NB)

        if args.check:
            if current != updated:
                stale.append(area["doc"])
            continue
        if current != updated:
            path.write_text(updated, encoding="utf-8")
            written += 1

    if args.check:
        if stale:
            print("STALE concept tables:")
            for doc in stale:
                print(f"  {doc}")
            print("Run: python scripts/render_concepts.py")
            return 1
        print(f"{len(areas)} concept tables are up to date")
        return 0

    total = sum(len(by_area[a['id']]) for a in areas)
    print(f"rendered {len(areas)} area tables ({total} capabilities), "
          f"{written} file(s) changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

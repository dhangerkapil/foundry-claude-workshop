"""Audit executed notebooks in .artifacts/executed.

This exists because "the notebook ran" is a weaker claim than it sounds. A
notebook can execute cleanly and still teach nothing, because every interesting
cell was wrapped in a try/except that printed "skipped". This script reports
what actually happened so a reviewer does not have to take an execution log on
trust.

Reported per notebook:
  cells    - number of code cells
  ran      - code cells that produced any output at all
  err      - cells that raised (an uncaught error output)
  skip     - cells whose output contains a skip marker
  net      - cells that show evidence of a real network round trip

A notebook with err=0 but net=0 executed successfully and proved nothing.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ROOT = REPO
EXECUTED = REPO / ".artifacts" / "executed"

SKIP_MARKERS = (
    "live calls skipped:",
    "skipped live ",
    "skipped because the foundry client is unavailable",
    "claude code cli: not found",
    "claude agent sdk container is not deployed",
    "not deployed (http 404)",
    "claude-agent-sdk not installed",
    "no gpt control deployment",
)

# Evidence that a cell actually talked to the endpoint. These strings come from
# what the shared helpers in fsi_workshop actually print - `usage: in N out N
# stop=... | N ms` and the budget footer - plus the raw field names used when a
# notebook prints the response object directly. The list was built by reading
# executed output, not inferred; a marker set that does not match the helpers
# produces false "no network evidence" reports.
#
# That failure happened. The original set covered only the Messages API, so
# Notebooks 34-36 drive the Agents API control plane and print agent
# ids, run states and version tables instead of token usage - were reported as
# having made no network call, despite taking 30-100s and creating real agents
# in the project. A gate that cries wolf on a third of a track gets ignored,
# which is worse than not having it. The Agents API group below was added by
# reading the executed output of those three labs.
NETWORK_MARKERS = (
    # Messages API - the fsi_workshop helpers and raw response fields.
    "input_tokens",
    "output_tokens",
    "cache_read",
    "cache_creation",
    "stop_reason",
    "stop=",
    "usage:",
    "request(s)",
    "ceiling",
    "msg_",
    "status_code",
    " ms",
    # Agents API - service-assigned identifiers and states that cannot be
    # produced locally. `asst_`/`toolbox_` are server-minted ids, `principal_id`
    # only exists once the platform has created an agent identity, and
    # `request id` appears in service error payloads.
    #
    # All markers must be lowercase: the blob they are matched against is
    # lowercased first, so a marker with a capital letter silently never fires.
    # `test_network_markers_are_lowercase` enforces that.
    "asst_",
    "toolbox_",
    "principal_id",
    "request id",
    "run_status",
    "create_status",
    "default version",
    ":active",
)


def has_network_evidence(blob: str) -> bool:
    """Return True when ``blob`` shows a cell actually reached the service.

    Split out from ``audit`` so the marker set can be tested directly. The
    artifacts it normally reads live in gitignored ``.artifacts/``, so a test
    driven by real notebooks would skip in CI - which is exactly where a
    silently-wrong marker set does the most damage.
    """
    lowered = blob.lower()
    return any(marker in lowered for marker in NETWORK_MARKERS)


def has_skip_evidence(blob: str) -> bool:
    """Recognise an omitted live path without matching ordinary limitation prose."""
    lowered = blob.lower()
    return any(marker in lowered for marker in SKIP_MARKERS)

# Notebooks that are local by design and must NOT be flagged for making no
# model call. Each entry needs a reason, so that "it is on the allowlist" is
# never a way to hide a notebook that quietly stopped working.
#
# Keyed by the notebook's *slug* - its filename with the leading sequence
# number and the .ipynb suffix removed - not by its path. This allowlist has
# already been silently disarmed twice by restructuring: once when the labs
# were flattened, and once when they were split into capability folders. Both
# times it kept reporting "0 local by design" while claiming a pass. A slug
# survives both a renumbering and a move.
LOCAL_BY_DESIGN = {
    "pii-and-redaction": (
        "Redaction is deliberately shown as a pre-call step. The whole point is "
        "that PII never reaches the endpoint, so a model call here would "
        "contradict the lesson."
    ),
    "hosting-and-capacity-probe": (
        "Hosting, capability and capacity questions are answered from the Azure "
        "control plane via `az`, not from inference. Spending tokens to learn "
        "which deployment you are on would be the wrong lesson, and the lab has "
        "to work before an inference path does."
    ),
}


def slug(path: str) -> str:
    """Notebook identity that survives renumbering and folder moves."""
    stem = path.rsplit("/", 1)[-1].removesuffix(".ipynb")
    return re.sub(r"^\d+-", "", stem)


def _text(output: dict) -> str:
    if "text" in output:
        value = output["text"]
        return "".join(value) if isinstance(value, list) else str(value)
    data = output.get("data", {})
    if "text/plain" in data:
        value = data["text/plain"]
        return "".join(value) if isinstance(value, list) else str(value)
    if output.get("output_type") == "error":
        return "\n".join(output.get("traceback", []))
    return ""


def audit(path: Path) -> dict:
    nb = json.loads(path.read_text(encoding="utf-8"))
    cells = 0
    ran = 0
    err = 0
    skip = 0
    net = 0
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        if not "".join(cell.get("source", [])).strip():
            continue
        cells += 1
        outputs = cell.get("outputs", [])
        if outputs:
            ran += 1
        blob = "\n".join(_text(o) for o in outputs).lower()
        if any(o.get("output_type") == "error" for o in outputs):
            err += 1
        if has_skip_evidence(blob):
            skip += 1
        if has_network_evidence(blob):
            net += 1
    return {
        "path": str(path.relative_to(EXECUTED)).replace("\\", "/"),
        "cells": cells,
        "ran": ran,
        "err": err,
        "skip": skip,
        "net": net,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--match", default="", help="substring filter on path")
    parser.add_argument(
        "--require-network",
        action="store_true",
        help="exit non-zero if any matched notebook shows no network evidence",
    )
    parser.add_argument(
        "--require",
        action="store_true",
        help=(
            "exit non-zero when no execution evidence exists at all. Use in CI, "
            "where a missing .artifacts/executed must not be mistaken for a pass."
        ),
    )
    args = parser.parse_args()

    if not EXECUTED.is_dir():
        # `.artifacts/` is gitignored, so this is the normal state of a fresh
        # clone. Failing here would tell a new contributor the repository is
        # broken when they have simply not run the notebooks live yet, which
        # costs money and needs credentials.
        #
        # The opposite failure matters more in CI, where "no evidence" must
        # never look like "evidence checked and fine". Hence --require.
        print(f"No executed notebooks at {EXECUTED}")
        if args.require:
            print("--require was set: absent evidence is a failure here.")
            return 1
        print(
            "SKIPPED, not passed. This gate proves nothing until you run:\n"
            "  python scripts/run_notebooks.py --match 02-\n"
            "Pass --require to make missing evidence a hard failure (use in CI)."
        )
        return 0

    rows = [
        audit(p)
        for p in sorted(EXECUTED.rglob("*.ipynb"))
        if args.match in str(p.relative_to(EXECUTED)).replace("\\", "/")
    ]
    if not rows:
        print(f"No executed notebooks matched {args.match!r}")
        return 1

    # Evidence is filed under whatever layout existed when the notebooks were
    # last run live, which is not necessarily the current one. Where a slug
    # still resolves it is the same notebook, so report it under the path a
    # reader can actually open, and keep the captured path for anything that
    # no longer resolves.
    current = {
        slug(p.name): str(p.relative_to(ROOT)).replace("\\", "/")
        for p in ROOT.rglob("*.ipynb")
        if ".artifacts" not in p.parts and ".venv" not in p.parts
    }
    stale = []
    for r in rows:
        resolved = current.get(slug(r["path"]))
        if resolved:
            r["path"] = resolved
        else:
            stale.append(r["path"])
    rows.sort(key=lambda r: r["path"])

    width = max(len(r["path"]) for r in rows)
    print(f"{'notebook'.ljust(width)}  cells  ran  err  skip  net")
    print("-" * (width + 26))
    for r in rows:
        flag = ""
        if r["err"]:
            flag = "  <- ERRORS"
        elif slug(r["path"]) in LOCAL_BY_DESIGN:
            flag = "  (local by design)"
        elif r["net"] == 0:
            flag = "  <- no network evidence"
        elif r["skip"]:
            flag = f"  <- {r['skip']} skipped"
        print(
            f"{r['path'].ljust(width)}  {r['cells']:5d}  {r['ran']:3d}  "
            f"{r['err']:3d}  {r['skip']:4d}  {r['net']:3d}{flag}"
        )

    errored = [r for r in rows if r["err"]]
    silent = [r for r in rows if r["net"] == 0 and slug(r["path"]) not in LOCAL_BY_DESIGN]
    print()
    print(
        f"{len(rows)} notebooks, {len(errored)} with errors, "
        f"{len(silent)} with no network evidence "
        f"({len([r for r in rows if slug(r['path']) in LOCAL_BY_DESIGN])} local by design)"
    )
    for r in silent:
        print(f"  no network evidence: {r['path']}")

    # Evidence is captured under whatever layout existed when the notebooks were
    # last run live. Say so rather than let a reader assume these paths are
    # current, and name the cost of refreshing them.
    if stale:
        print()
        print(
            f"note: {len(stale)} evidence path(s) no longer match a notebook in "
            "the repository. The runs were real, but they predate a "
            "restructuring. Refresh with scripts/run_notebooks.py, which costs "
            "tokens and needs live credentials."
        )
        for path in sorted(stale):
            print(f"  unresolved: {path}")

    if errored:
        return 1
    if args.require_network and silent:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

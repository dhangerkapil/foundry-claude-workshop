"""Build .ipynb workshop notebooks from plain-text cell specs.

Why a builder rather than hand-edited JSON: notebook JSON is unreviewable in a
pull request. A one-character change to a code cell shows up as a whole-line
diff full of escaped newlines, and merge conflicts in `outputs` are close to
unresolvable. Keeping the source of truth in `notebooks_src/*.py` means the
review happens on readable Python, and the .ipynb is a build artefact that can
be regenerated at any time.

REJECTED: committing hand-authored .ipynb files directly, because they cannot be
reviewed or merged sensibly and they accumulate stale execution counts and
outputs that mislead learners about what the code currently does.

REJECTED: jupytext, because it adds a dependency and a round-trip format that
learners would need to understand before they could edit a cell. The workshop
should not require tooling knowledge that is not about Claude or Foundry.

Usage::

    python scripts\\build_notebooks.py            # build everything
    python scripts\\build_notebooks.py --check    # fail if any .ipynb is stale
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

if __package__:
    from .workshop_catalog import notebook_specs
else:
    from workshop_catalog import notebook_specs

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "notebooks_src"

# Matches the kernelspec used by the reference workshop so a learner who has
# both repos open does not have to switch kernels.
KERNELSPEC = {
    "display_name": ".venv",
    "language": "python",
    "name": "python3",
}
LANGUAGE_INFO = {
    "codemirror_mode": {"name": "ipython", "version": 3},
    "file_extension": ".py",
    "mimetype": "text/x-python",
    "name": "python",
    "nbconvert_exporter": "python",
    "pygments_lexer": "ipython3",
    "version": "3.11.0",
}

MD = "#%% md"
CODE = "#%% code"


def _split_source(text: str) -> list[str]:
    """Split into nbformat's list-of-lines-with-trailing-newlines form."""
    lines = text.split("\n")
    while lines and lines[-1].strip() == "":
        lines.pop()
    if not lines:
        return []
    return [line + "\n" for line in lines[:-1]] + [lines[-1]]


def parse_spec(path: Path) -> list[dict]:
    """Parse a spec file into notebook cells.

    The format is deliberately dumb: a line that is exactly ``#%% md`` or
    ``#%% code`` starts a new cell of that type. Everything else is content.
    """
    cells: list[dict] = []
    kind: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if kind is None:
            return
        source = _split_source("\n".join(buf))
        if not source:
            return
        if kind == "md":
            cells.append({"cell_type": "markdown", "metadata": {},
                          "source": source})
        else:
            cells.append({"cell_type": "code", "execution_count": None,
                          "metadata": {}, "outputs": [], "source": source})

    for raw in path.read_text(encoding="utf-8").splitlines():
        stripped = raw.strip()
        if stripped == MD:
            flush()
            kind, buf = "md", []
        elif stripped == CODE:
            flush()
            kind, buf = "code", []
        else:
            buf.append(raw)
    flush()
    if not cells:
        raise ValueError(f"{path.name}: no cells found. Did you forget a "
                         f"'{MD}' or '{CODE}' marker on its own line?")
    return cells


def build_notebook(cells: list[dict]) -> dict:
    return {
        "cells": cells,
        "metadata": {"kernelspec": KERNELSPEC, "language_info": LANGUAGE_INFO},
        "nbformat": 4,
        "nbformat_minor": 2,
    }


def continuation_cell(spec: Path, specs: list[Path]) -> dict:
    """Add navigation that cannot drift when notebooks move or are renumbered."""
    index = specs.index(spec)
    current = _target_for(spec)
    if index + 1 < len(specs):
        next_target = _target_for(specs[index + 1])
        link = os.path.relpath(next_target, current.parent).replace("\\", "/")
        body = (
            "<!-- Generated from the global notebook order by build_notebooks.py. -->\n"
            "## Continue\n\n"
            f"Next: [`{next_target.name}`]({link}). Keep the same environment and "
            "continue in global number order."
        )
    else:
        cleanup = REPO_ROOT / "docs" / "delivery" / "cleanup.md"
        link = os.path.relpath(cleanup, current.parent).replace("\\", "/")
        body = (
            "<!-- Generated from the global notebook order by build_notebooks.py. -->\n"
            "## Finish and clean up\n\n"
            f"You have completed all {len(specs)} notebooks. Review "
            f"[the resource inventory and cleanup ownership]({link}) before "
            "leaving hosted agents running."
        )
    return {
        "cell_type": "markdown",
        "metadata": {"generated": True},
        "source": _split_source(body),
    }


def _target_for(spec: Path) -> Path:
    """`notebooks_src\\a\\b\\1-x.py` -> `a\\b\\1-x.ipynb` at the repo root."""
    return REPO_ROOT / spec.relative_to(SRC_DIR).with_suffix(".ipynb")


def lint_code_cells(specs: list[Path]) -> int:
    """Lint only the code cells of every spec.

    A spec interleaves markdown with Python, so ruff cannot parse the file as a
    whole and `notebooks_src` is excluded from `ruff check .`. Without this,
    the Python that learners actually run would be the only unlinted code in
    the repository, which is exactly backwards.

    Each spec's code cells are concatenated into one temporary module and
    linted. Cell boundaries are not real scope boundaries in a notebook either,
    so a name defined in cell 3 and used in cell 9 is correct in both.

    Line length is not enforced here. Notebook cells legitimately contain long
    literal strings such as prompts and URLs, and wrapping those to satisfy a
    linter makes the teaching material worse.

    F401 and F811 are ignored because a teaching notebook often re-imports a
    name next to the cell that uses it, so the learner can run that cell alone.
    F704 is ignored because top-level `await` is valid in an IPython kernel and
    is the normal way to call an async SDK from a notebook.
    """
    import shutil
    import subprocess
    import tempfile

    ruff = shutil.which("ruff")
    ruff_cmd = [ruff] if ruff else [sys.executable, "-m", "ruff"]

    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        mapping: dict[Path, Path] = {}
        for spec in specs:
            cells = parse_spec(spec)
            code = "\n\n".join(
                "".join(c["source"]) for c in cells if c["cell_type"] == "code"
            )
            if not code.strip():
                continue
            flat = spec.relative_to(SRC_DIR).as_posix().replace("/", "__")
            out = tmpdir / flat
            out.write_text(code + "\n", encoding="utf-8")
            mapping[out] = spec

        if not mapping:
            print("no code cells to lint")
            return 0

        proc = subprocess.run(  # noqa: S603 - argv built from a resolved executable
            [*ruff_cmd, "check", "--no-cache", "--isolated",
             "--select", "F,E9", "--ignore", "F401,F811,F704",
             "--output-format", "concise", str(tmpdir)],
            capture_output=True, text=True, check=False,
        )
        output = (proc.stdout or "") + (proc.stderr or "")
        if proc.returncode != 0:
            # Map temp filenames back to the spec the author has to edit.
            for tmp_path, spec in mapping.items():
                output = output.replace(
                    str(tmp_path), str(spec.relative_to(REPO_ROOT))
                )
            print("code-cell lint FAILED:\n")
            print(output.strip())
            failures = 1
        else:
            print(f"code cells clean in {len(mapping)} spec(s)")

    return failures


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="do not write; exit 1 if any notebook is stale")
    ap.add_argument("--lint", action="store_true",
                    help="lint the Python in code cells and exit")
    args = ap.parse_args(argv)

    if not SRC_DIR.exists():
        print(f"no spec directory at {SRC_DIR}")
        return 1

    try:
        specs = notebook_specs(repo_root=REPO_ROOT)
    except ValueError as exc:
        print(f"ERROR {exc}")
        return 1
    if not specs:
        print(f"no specs found under {SRC_DIR}")
        return 1

    if args.lint:
        return lint_code_cells(specs) or lint_specs(specs)

    stale: list[Path] = []
    written = 0
    for spec in specs:
        target = _target_for(spec)
        try:
            cells = parse_spec(spec)
            cells.append(continuation_cell(spec, specs))
            nb = build_notebook(cells)
        except ValueError as exc:
            print(f"ERROR {exc}")
            return 1
        # Trailing newline keeps git and most editors happy.
        text = json.dumps(nb, indent=1, ensure_ascii=False) + "\n"
        if args.check:
            # read_text applies universal newlines, so this comparison is
            # already newline-insensitive and --check will not fail merely
            # because CI is on Linux and the author was on Windows.
            current = target.read_text(encoding="utf-8") if target.exists() else ""
            if current != text:
                stale.append(target)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        # newline="\n" is deliberate. Path.write_text would emit CRLF on
        # Windows, which .gitattributes then normalises to LF on commit - so
        # every notebook would show as modified in `git status` immediately
        # after a clean build. Writing LF directly makes the working tree and
        # the repository agree on every platform.
        with target.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        written += 1
        print(f"built {target.relative_to(REPO_ROOT)}  "
              f"({len(nb['cells'])} cells)")

    if args.check:
        if stale:
            print("STALE notebooks - run `python scripts/build_notebooks.py`:")
            for p in stale:
                print(f"  {p.relative_to(REPO_ROOT)}")
            return 1
        print(f"all {len(specs)} notebook(s) up to date")
        return 0

    print(f"\n{written} notebook(s) built from {SRC_DIR.name}/")
    return 0

def lint_specs(specs: list[Path]) -> int:
    """Lightweight style lint for plain-text notebook specs."""
    forbidden = [
        ("Azure AI Foundry", "Use Microsoft Foundry."),
        ("production", "Use PoC or MVP for customer workshop work."),
        ("\u2014", "Use a plain ASCII hyphen."),
        ("\u2013", "Use a plain ASCII hyphen."),
    ]
    failures: list[str] = []
    for spec in specs:
        text = spec.read_text(encoding="utf-8")
        if MD not in text or CODE not in text:
            failures.append(f"{spec.relative_to(REPO_ROOT)}: missing cell markers")
        for needle, message in forbidden:
            if needle in text:
                failures.append(
                    f"{spec.relative_to(REPO_ROOT)}: forbidden {needle!r}. {message}"
                )
    if failures:
        print("notebook spec lint FAILED:")
        for failure in failures:
            print(f"  {failure}")
        return 1
    print(f"lint passed for {len(specs)} notebook spec(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

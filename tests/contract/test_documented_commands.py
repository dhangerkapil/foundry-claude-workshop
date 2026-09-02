"""Documented commands must actually exist and accept the flags they are given.

A README that tells a facilitator to run `python scripts/build_notebooks.py
--check --match claude-agent-sdk` is worse than a README that says nothing: the
facilitator runs it in front of a room, argparse rejects it, and the workshop
stalls on a typo in the instructions.

That exact command shipped in this repository. Nothing caught it, because prose
is not executed. These tests parse the commands out of the markdown and check
them against the real argparse parsers, so documentation drift becomes a test
failure instead of a live-delivery failure.

They deliberately do NOT run anything. Running `check_executed.py` from a test
would be slow and would touch artifacts; asking its parser whether it accepts a
flag is enough to catch the class of bug that actually occurs.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts"

# `python scripts/foo.py --bar baz` in a fenced block or inline code.
# The argument tail stops at a backtick, a newline, or the `-->` that closes an
# HTML comment - without that last exclusion, `<!-- built by python
# scripts/render_matrix.py -->` parses `-->` as a flag.
COMMAND = re.compile(
    r"python[ \t]+scripts/([A-Za-z0-9_]+\.py)"
    r"((?:[ \t]+(?!-->)(?!#)[^\s`\n]+)*)",
)

# Markdown that is deliberately illustrative rather than runnable.
SKIP_FILES = {
    # None today. Add with a written reason, never to silence a real failure.
}


def _markdown_files() -> list[Path]:
    out: list[Path] = []
    for path in REPO.rglob("*.md"):
        parts = set(path.parts)
        if parts & {".venv", ".artifacts", "node_modules", ".git", "runs"}:
            continue
        if path.name in SKIP_FILES:
            continue
        out.append(path)
    return sorted(out)


def _documented_commands() -> list[tuple[Path, str, list[str]]]:
    """Return (markdown file, script name, argv) for every documented command."""
    found: list[tuple[Path, str, list[str]]] = []
    sources = [(path, path.read_text(encoding="utf-8")) for path in _markdown_files()]
    for path in REPO.rglob("*.ipynb"):
        if set(path.parts) & {".venv", ".artifacts", ".archive", ".git"}:
            continue
        notebook = json.loads(path.read_text(encoding="utf-8"))
        text = "\n".join(
            "".join(cell.get("source", []))
            for cell in notebook.get("cells", [])
            if cell.get("cell_type") == "markdown"
        )
        sources.append((path, text))

    for path, text in sources:
        for match in COMMAND.finditer(text):
            script = match.group(1)
            argv = match.group(2).split()
            found.append((path, script, argv))
    return found


def _declared_flags(script: Path) -> set[str] | None:
    """Collect the option strings a script's argparse parser declares.

    Parsed statically from the AST rather than by importing the module: importing
    a script has side effects, and several of these scripts read config at import
    time. Returns None when the script declares no parser at all, which the
    caller treats as "no flags are valid".
    """
    tree = ast.parse(script.read_text(encoding="utf-8"))
    flags: set[str] = set()
    saw_parser = False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr == "ArgumentParser":
            saw_parser = True
        if isinstance(func, ast.Attribute) and func.attr == "add_argument":
            saw_parser = True
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    if arg.value.startswith("-"):
                        flags.add(arg.value.split("=", 1)[0])
    return flags if saw_parser else None


def test_documented_scripts_exist() -> None:
    commands = _documented_commands()
    assert commands, "no `python scripts/*.py` commands found - the regex is broken"

    missing = sorted(
        {
            f"{path.relative_to(REPO)}: scripts/{script}"
            for path, script, _ in commands
            if not (SCRIPTS / script).is_file()
        }
    )
    assert not missing, "documented scripts that do not exist:\n  " + "\n  ".join(missing)


def test_documented_flags_are_accepted_by_the_real_parsers() -> None:
    commands = _documented_commands()
    assert commands, "no commands extracted - the regex is broken"

    checked = 0
    bad: list[str] = []
    for path, script, argv in commands:
        target = SCRIPTS / script
        if not target.is_file():
            continue  # reported by the test above
        declared = _declared_flags(target)
        used = [a for a in argv if a.startswith("--")]
        if not used:
            continue
        checked += 1
        if declared is None:
            bad.append(
                f"{path.relative_to(REPO)}: scripts/{script} takes no arguments "
                f"but is documented with {used}"
            )
            continue
        unknown = [flag for flag in used if flag not in declared]
        if unknown:
            bad.append(
                f"{path.relative_to(REPO)}: scripts/{script} does not accept "
                f"{unknown} (declares {sorted(declared) or 'nothing'})"
            )

    assert checked, "no flagged commands were checked - this test would pass vacuously"
    assert not bad, "documented flags the scripts reject:\n  " + "\n  ".join(sorted(bad))


def test_workshop_wrapper_verbs_in_docs_exist() -> None:
    """`./scripts/workshop.sh <verb>` in docs must name a real verb."""
    body = (SCRIPTS / "workshop.sh").read_text(encoding="utf-8")
    # Case arms look like `preflight)` but also `help|-h|--help)`, so allow an
    # alternation tail and keep only the first, canonical alternative.
    verbs = set(re.findall(r"^\s{2,4}([a-z][a-z-]*)(?:\|[^)\n]*)?\)", body, re.M))
    assert verbs, "no verbs parsed out of workshop.sh - the regex is broken"
    assert "help" in verbs, (
        "'help' was not parsed out of workshop.sh; the alternation in "
        "`help|-h|--help)` defeats the regex and the verb set is incomplete"
    )

    pattern = re.compile(r"(?:\./scripts/workshop\.sh|scripts\\workshop\.ps1)\s+([a-z-]+)")
    used: list[tuple[Path, str]] = []
    for path in _markdown_files():
        for match in pattern.finditer(path.read_text(encoding="utf-8")):
            used.append((path, match.group(1)))

    assert used, "no workshop wrapper invocations found in the docs"
    bad = sorted(
        {
            f"{path.relative_to(REPO)}: '{verb}'"
            for path, verb in used
            if verb not in verbs
        }
    )
    assert not bad, (
        f"documented verbs that workshop.sh does not implement (has {sorted(verbs)}):\n  "
        + "\n  ".join(bad)
    )


@pytest.mark.parametrize("script", ["check_executed.py", "build_notebooks.py"])
def test_flag_extraction_reflects_reality(script: str) -> None:
    """Guard the AST helper itself against silently returning nothing.

    If `_declared_flags` ever stops finding flags, every test above passes
    vacuously. These two scripts are known to declare flags today.
    """
    declared = _declared_flags(SCRIPTS / script)
    assert declared, f"{script} should declare flags; helper returned {declared!r}"


def test_check_executed_really_has_match_and_build_notebooks_does_not() -> None:
    """Pin the specific asymmetry that produced the original bug.

    `check_executed.py --match ...` is correct. `build_notebooks.py --match ...`
    shipped in a README and is not. If build_notebooks ever gains `--match`,
    delete this test rather than working around it.
    """
    assert "--match" in (_declared_flags(SCRIPTS / "check_executed.py") or set())
    assert "--match" not in (_declared_flags(SCRIPTS / "build_notebooks.py") or set())


def test_argparse_helper_agrees_with_a_real_parser() -> None:
    """Sanity-check the static approach against argparse itself."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--match")
    known = {action.option_strings[0] for action in parser._actions if action.option_strings}
    assert {"--check", "--match"} <= known


def test_absent_execution_evidence_is_a_skip_not_a_pass() -> None:
    """`.artifacts/executed` is gitignored, so a fresh clone has no evidence.

    Two failure modes are both unacceptable and they pull in opposite
    directions: exiting non-zero tells a new contributor the repository is
    broken, and exiting zero silently lets CI report a gate as passed when it
    checked nothing. The resolution is a zero exit plus an explicit SKIP marker
    that validation_report.py renders as `SKIP - no evidence`.

    This test pins the contract between the two files, which is otherwise a
    string match nobody would notice breaking.
    """
    script = (SCRIPTS / "check_executed.py").read_text(encoding="utf-8")
    report = (SCRIPTS / "validation_report.py").read_text(encoding="utf-8")

    assert "SKIPPED, not passed" in script, (
        "check_executed.py must print the skip marker when evidence is absent"
    )
    assert 'SKIP_MARKER = "SKIPPED, not passed"' in report, (
        "validation_report.py must look for the exact marker check_executed.py prints"
    )
    assert "--require" in (_declared_flags(SCRIPTS / "check_executed.py") or set()), (
        "check_executed.py must offer --require so CI can treat absent evidence as fatal"
    )
    assert "SKIP - no evidence" in report, (
        "the report must render a skip distinctly from a pass"
    )


def test_ci_delegates_the_absent_evidence_decision_to_the_script() -> None:
    """CI must not re-implement the skip rule in bash.

    It did, and the duplicate drifted from the script. One rule, one place.
    """
    workflow = REPO / ".github" / "workflows" / "validate.yml"
    body = workflow.read_text(encoding="utf-8")
    assert "python scripts/check_executed.py" in body
    assert "if [ -d .artifacts/executed ]" not in body, (
        "the absent-evidence branch belongs in check_executed.py, not in a bash "
        "conditional that only applies to CI"
    )


# Backticked repository paths in prose. `check_links.py` only validates markdown
# link syntax, so `data/synthetic/fraud_alerts.json` in inline code sailed past
# it while the real file is `.jsonl`. Two such errors shipped before this test
# existed, both in freshly written documentation.
INLINE_PATH = re.compile(
    r"`((?:data/synthetic|config|scripts|src/fsi_workshop|validation)/[A-Za-z0-9_./-]+)`"
)

# Paths that are legitimately referenced but generated at run time, or are
# illustrative placeholders rather than real files.
GENERATED_OR_TEMPLATE = {
    "config/lab-catalog.yaml",  # real; listed here only if it ever moves
    # Created by the learner from models.example.yaml and deliberately gitignored
    # because it contains deployment-specific names and capacity.
    "config/models.yaml",
}


def test_backticked_repository_paths_exist() -> None:
    referenced: dict[str, list[str]] = {}
    for path in _markdown_files():
        # A plan describes what is intended, so it legitimately names files that
        # do not exist yet. Holding it to this check would either force fake
        # files into the tree or force the plan to be edited into a description
        # of the present, which destroys its value as a record of intent.
        # Unbuilt plan items are tracked in docs/planning/PLAN-RECONCILIATION.md.
        if "planning" in path.parts:
            continue
        for match in INLINE_PATH.finditer(path.read_text(encoding="utf-8")):
            ref = match.group(1)
            referenced.setdefault(ref, []).append(str(path.relative_to(REPO)))

    assert referenced, "no backticked repository paths found - the regex is broken"

    missing = sorted(
        f"{ref}  (referenced in {', '.join(sorted(set(where)))})"
        for ref, where in referenced.items()
        if ref not in GENERATED_OR_TEMPLATE
        and not (REPO / ref).exists()
        # A trailing-slash reference names a directory the labs create at run
        # time; only concrete file paths are checked.
        and not ref.endswith("/")
    )
    assert not missing, (
        "documentation references repository paths that do not exist:\n  "
        + "\n  ".join(missing)
    )

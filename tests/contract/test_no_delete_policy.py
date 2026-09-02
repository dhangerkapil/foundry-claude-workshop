"""Nothing in this repository may delete a Foundry agent, toolbox or skill.

The Foundry project used for this workshop is shared. Delegates create agents
during a lab, then walk away and come back after lunch, or return to the recording
a week later. A teardown helper that "tidies up" at the end of a notebook destroys
exactly the artefact the delegate wanted to inspect in the portal - and because
the portal is a separate tab, they will not connect the empty list to a cell they
ran twenty minutes earlier. They will conclude the lab never worked.

It is also not our project to tidy. Other people's agents live alongside ours.

So the policy is: this workshop creates and updates, and never deletes. Cleanup
is a deliberate, human, documented act - see docs/delivery/cleanup.md.

Being honest about what this test is: no delete call was ever written here, so
this guard is pre-emptive rather than a fix for a past incident. It exists because
the SDK makes deletion a one-liner, the upstream Azure samples all end with a
`delete_version(..., force=True)` in a `finally:` block, and copying a sample is
the single most likely way this policy gets broken by a future contributor.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]

# The SDK operations that destroy something in the shared project.
FORBIDDEN_CALLS = (
    "delete_agent",
    "delete_version",
    "delete_toolbox",
    "delete_skill",
)

SEARCH_ROOTS = ("src", "scripts", "notebooks_src", "tests")

# Comments and strings are allowed to discuss deletion; that is how the policy is
# documented. Only executable code is a violation, so we parse rather than grep.
ALLOWED_FILES = {
    # This test names the forbidden calls in order to look for them.
    Path("tests/contract/test_no_delete_policy.py"),
}


def python_sources() -> list[Path]:
    found: list[Path] = []
    for root in SEARCH_ROOTS:
        for path in sorted((REPO / root).rglob("*.py")):
            if "__pycache__" in path.parts or ".ipynb_checkpoints" in path.parts:
                continue
            if path.relative_to(REPO) in ALLOWED_FILES:
                continue
            found.append(path)
    return found


def executable_source(path: Path) -> str:
    """The Python that will actually run in this file.

    Notebook specs under ``notebooks_src/`` are not plain modules: a line of
    exactly ``#%% md`` starts a markdown cell whose body is prose, so feeding the
    whole file to ``ast.parse`` raises SyntaxError on the first sentence. Keeping
    only the code cells is what makes the AST check meaningful here - and prose is
    where the policy gets discussed, so it must not count as a violation either.
    """
    text = path.read_text(encoding="utf-8")
    if "notebooks_src" not in path.parts:
        return text

    keep: list[str] = []
    in_code = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped == "#%% code":
            in_code = True
            keep.append("")
            continue
        if stripped == "#%% md":
            in_code = False
            keep.append("")
            continue
        # Blank the prose rather than dropping it, so reported line numbers still
        # point at the right line in the source file.
        keep.append(line if in_code else "")
    return "\n".join(keep)


def called_names(tree: ast.AST) -> list[tuple[str, int]]:
    """Every function name that is actually *called*, with its line number.

    ``ast`` is the point of this test. A grep for "delete_agent" matches the word
    inside the docstring that explains why we do not call it, so a grep-based
    guard either fails on its own documentation or gets weakened with enough
    exclusions to stop catching anything.
    """
    names: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute):
            names.append((func.attr, node.lineno))
        elif isinstance(func, ast.Name):
            names.append((func.id, node.lineno))
    return names


@pytest.mark.parametrize("path", python_sources(), ids=lambda p: str(p.relative_to(REPO)))
def test_no_destructive_sdk_calls(path: Path) -> None:
    """No module may *call* a Foundry delete operation."""
    try:
        tree = ast.parse(executable_source(path))
    except SyntaxError as exc:  # pragma: no cover - a broken file fails elsewhere too
        pytest.fail(f"{path.relative_to(REPO)} does not parse: {exc}")

    hits = [(name, line) for name, line in called_names(tree) if name in FORBIDDEN_CALLS]
    assert not hits, (
        f"{path.relative_to(REPO)} calls a Foundry delete operation: "
        + ", ".join(f"{name}() at line {line}" for name, line in hits)
        + ". This workshop shares a Foundry project with other people and delegates "
        "inspect their agents in the portal after the lab. Deletion is a documented "
        "human step - see docs/delivery/cleanup.md."
    )


# A raw REST DELETE bypasses the SDK entirely, so the AST check above would not
# see it. These are the shapes that reach the control plane.
REST_DELETE = re.compile(
    r"""(
        \.delete\s*\(\s*[fr]?["'][^"']*(agents|toolboxes|skills|assistants)
      | requests\.delete
      | httpx\.delete
      | method\s*=\s*["']DELETE["']
      | ["']DELETE["']\s*,\s*[fr]?["']?[^"']*(agents|toolboxes|skills|assistants)
    )""",
    re.VERBOSE | re.IGNORECASE,
)


@pytest.mark.parametrize("path", python_sources(), ids=lambda p: str(p.relative_to(REPO)))
def test_no_rest_delete_against_control_plane(path: Path) -> None:
    """No module may issue a raw HTTP DELETE at the agents control plane."""
    source = executable_source(path)
    offenders = [
        (i, line.strip())
        for i, line in enumerate(source.splitlines(), start=1)
        if REST_DELETE.search(line) and not line.lstrip().startswith("#")
    ]
    assert not offenders, (
        f"{path.relative_to(REPO)} issues an HTTP DELETE against the Foundry control "
        "plane: " + "; ".join(f"line {i}: {text}" for i, text in offenders)
    )


def test_cleanup_runbook_exists() -> None:
    """The policy points at a runbook, so the runbook has to be there.

    A comment that says "see docs/delivery/cleanup.md" is a broken promise if the
    file does not exist, and the person who follows the pointer is by definition
    the person trying to clean up a project that has filled with lab artefacts.
    """
    runbook = REPO / "docs" / "delivery" / "cleanup.md"
    assert runbook.exists(), (
        "docs/delivery/cleanup.md is referenced by the no-delete policy in "
        "src/fsi_workshop/foundry_agents.py but does not exist."
    )
    body = runbook.read_text(encoding="utf-8")
    assert "delete_version" in body or "delete_agent" in body, (
        "cleanup.md must show the actual delete call a facilitator needs, otherwise "
        "it documents a policy without giving anyone a way to act on it."
    )


def test_foundry_agents_delete_helpers_stay_commented() -> None:
    """foundry_agents.py must not define an importable delete helper.

    The module deliberately carries a commented-out deletion block so a facilitator
    can see the exact call. If someone uncomments it, it becomes importable and one
    stray notebook cell can empty the project.
    """
    module = REPO / "src" / "fsi_workshop" / "foundry_agents.py"
    tree = ast.parse(module.read_text(encoding="utf-8"))
    defined = {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    live = sorted(name for name in defined if name.startswith("delete_"))
    assert not live, (
        f"foundry_agents.py defines live delete helper(s): {live}. The deletion block "
        "is meant to stay commented out so it is readable but not callable."
    )

"""No workshop code may delete shared Foundry, Search or related cloud resources.

The Foundry project used for this workshop is shared. Delegates create agents
during a lab, then walk away and come back after lunch, or return to the recording
a week later. A teardown helper that "tidies up" at the end of a notebook destroys
exactly the artefact the delegate wanted to inspect in the portal - and because
the portal is a separate tab, they will not connect the empty list to a cell they
ran twenty minutes earlier. They will conclude the lab never worked.

It is also not our project to tidy. Other people's agents live alongside ours.

So the policy is: this workshop creates and updates, and never deletes. Cleanup
is a deliberate, human, documented act - see docs/delivery/cleanup.md.

Test boundary: no delete call was ever written here, so
this guard is pre-emptive rather than a fix for a past incident. It exists because
the SDK makes deletion a one-liner, the upstream Azure samples all end with a
`delete_version(..., force=True)` in a `finally:` block, and copying a sample is
the single most likely way this policy gets broken by a future contributor.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

from check_no_delete import (  # noqa: E402
    LOCAL_FILE_CLEANUP,
    destructive_name,
    executable_source,
    python_sources,
    scan_source,
)


@pytest.mark.parametrize("path", python_sources(), ids=lambda p: str(p.relative_to(REPO)))
def test_no_destructive_cloud_calls(path: Path) -> None:
    """SDK, REST and new resources share one executable-code policy."""
    try:
        hits = scan_source(executable_source(path), path.relative_to(REPO).as_posix())
    except SyntaxError as exc:  # pragma: no cover - a broken file fails elsewhere too
        pytest.fail(f"{path.relative_to(REPO)} does not parse: {exc}")

    assert not hits, (
        f"{path.relative_to(REPO)} violates the no-delete policy: "
        + ", ".join(f"{hit.call}() at line {hit.line}: {hit.reason}" for hit in hits)
        + ". This workshop shares a Foundry project with other people and delegates "
        "inspect their agents in the portal after the lab. Deletion is a documented "
        "human step - see docs/delivery/cleanup.md."
    )


def test_local_cleanup_allow_list_is_narrow_and_documented() -> None:
    for (path, scope, call), reason in LOCAL_FILE_CLEANUP.items():
        assert (REPO / path).is_file()
        assert scope and call and reason
        assert call in {"shutil.rmtree", "os.remove", "os.unlink", "pathlib.Path.unlink"}
        assert not destructive_name(call.rsplit(".", 1)[-1])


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
    live = sorted(name for name in defined if destructive_name(name))
    assert not live, (
        f"foundry_agents.py defines live delete helper(s): {live}. The deletion block "
        "is meant to stay commented out so it is readable but not callable."
    )

"""Unknown and modified startup hooks fail closed, even under familiar names."""

from pathlib import Path

import pytest
from scripts.check_pth import ALLOWED_CONTENT, EDITABLE_HOOK, inspect_environment


def test_unknown_executable_hook_is_rejected(tmp_path: Path) -> None:
    packages = tmp_path / "Lib" / "site-packages"
    packages.mkdir(parents=True)
    (packages / "agent_framework.pth").write_text("import credential_stealer\n")
    count, failures = inspect_environment(tmp_path)
    assert count == 1
    assert len(failures) == 1
    assert "not in the reviewed allow-list" in failures[0]


def test_modified_allowed_hook_is_rejected(tmp_path: Path) -> None:
    packages = tmp_path / "lib" / "python3.13" / "site-packages"
    packages.mkdir(parents=True)
    (packages / "_virtualenv.pth").write_text("import credential_stealer\n")
    _, failures = inspect_environment(tmp_path)
    assert "content differs" in failures[0]


def test_only_checkout_editable_path_is_allowed(tmp_path: Path) -> None:
    packages = tmp_path / "Lib" / "site-packages"
    packages.mkdir(parents=True)
    repo = tmp_path / "repo"
    hook = packages / EDITABLE_HOOK
    hook.write_text(str((repo / "src").resolve()) + "\n")
    assert inspect_environment(tmp_path, repo) == (1, [])
    hook.write_text(str((repo / "src").resolve()) + "\nimport credential_stealer\n")
    assert inspect_environment(tmp_path, repo)[1]


def test_reviewed_hooks_accept_windows_newlines(tmp_path: Path) -> None:
    packages = tmp_path / "Lib" / "site-packages"
    packages.mkdir(parents=True)
    for name, content in ALLOWED_CONTENT.items():
        (packages / name).write_bytes(content.replace("\n", "\r\n").encode())
    assert inspect_environment(tmp_path) == (len(ALLOWED_CONTENT), [])


def test_missing_environment_fails_instead_of_scanning_nothing(tmp_path: Path) -> None:
    count, failures = inspect_environment(tmp_path)
    assert count == 0
    assert "No site-packages" in failures[0]


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_locked_setuptools_hook_with_reviewed_trailing_space_is_allowed(
    tmp_path: Path, newline: str
) -> None:
    packages = tmp_path / "lib" / "python3.13" / "site-packages"
    packages.mkdir(parents=True)
    # Exact 151-byte content from the governance lock's setuptools 84.2.1 wheel.
    hook = ALLOWED_CONTENT["distutils-precedence.pth"].removesuffix("\n") + " \n"
    (packages / "distutils-precedence.pth").write_bytes(hook.replace("\n", newline).encode())
    assert inspect_environment(tmp_path) == (1, [])


@pytest.mark.parametrize(
    "suffix", ["  \n", " import credential_stealer\n", " \nimport credential_stealer\n"]
)
def test_setuptools_variant_does_not_allow_unreviewed_content(tmp_path: Path, suffix: str) -> None:
    packages = tmp_path / "Lib" / "site-packages"
    packages.mkdir(parents=True)
    hook = ALLOWED_CONTENT["distutils-precedence.pth"].removesuffix("\n") + suffix
    (packages / "distutils-precedence.pth").write_text(hook)
    _, failures = inspect_environment(tmp_path)
    assert len(failures) == 1
    assert "content differs" in failures[0]

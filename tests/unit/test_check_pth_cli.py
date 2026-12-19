"""The startup-hook checker refuses to give reassurance after normal startup."""

import subprocess
import sys
from pathlib import Path


def test_check_requires_no_site_flag(tmp_path: Path) -> None:
    result = subprocess.run(  # noqa: S603 -- fixed local checker, no untrusted shell
        [sys.executable, "scripts/check_pth.py", "--venv", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "Use python -S" in result.stderr


def test_clean_environment_can_be_scanned_without_loading_site(tmp_path: Path) -> None:
    packages = tmp_path / "Lib" / "site-packages"
    packages.mkdir(parents=True)
    (packages / "_virtualenv.pth").write_text("import _virtualenv")
    result = subprocess.run(  # noqa: S603 -- fixed local checker, no untrusted shell
        [sys.executable, "-S", "scripts/check_pth.py", "--venv", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "PASS: 1 .pth" in result.stdout

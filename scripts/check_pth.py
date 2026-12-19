"""Reject unreviewed Python startup hooks before running the installed environment.

Run with ``python -S scripts/check_pth.py --venv .venv``. ``-S`` is essential:
otherwise Python executes .pth imports before this checker can inspect them.
The allow-list checks both filenames and content; a familiar name is not trust.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# Reviewed startup hooks from virtualenv, setuptools and pywin32. Compare
# normalized newlines so that the same wheel works on Windows and Unix.
ALLOWED_CONTENT = {
    "_virtualenv.pth": "import _virtualenv\n",
    "distutils-precedence.pth": (
        "import os; var = 'SETUPTOOLS_USE_DISTUTILS'; "
        "enabled = os.environ.get(var, 'local') == 'local'; "
        "enabled and __import__('_distutils_hack').add_shim();\n"
    ),
    "pywin32.pth": (
        "# .pth file for the PyWin32 extensions\n"
        "win32\nwin32\\lib\npythonwin\n"
        "# And some hackery to deal with environments where the post_install script\n"
        "# isn't run.\nimport pywin32_bootstrap\n"
    ),
}
# setuptools 84.2.1's locked wheel carries one space before the final newline.
# The hook and _distutils_hack were reviewed as text and match the pinned wheel:
# ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2.
# Keep this exact variant; stripping arbitrary whitespace would widen the gate.
REVIEWED_CONTENT_VARIANTS = {
    "distutils-precedence.pth": (
        "import os; var = 'SETUPTOOLS_USE_DISTUTILS'; "
        "enabled = os.environ.get(var, 'local') == 'local'; "
        "enabled and __import__('_distutils_hack').add_shim(); \n",
    ),
}
EDITABLE_HOOK = "_editable_impl_fsi_workshop.pth"


def inspect_environment(venv: Path, repo: Path = REPO) -> tuple[int, list[str]]:
    """Return scanned hook count and failures; never import installed packages."""
    locations = [venv / "Lib" / "site-packages"]
    for lib in ("lib", "lib64"):
        locations.extend((venv / lib).glob("python*/site-packages"))
    locations = sorted({path.resolve() for path in locations if path.is_dir()})
    if not locations:
        return 0, [f"No site-packages directory found in {venv}"]

    count = 0
    failures = []
    for location in locations:
        for hook in sorted(location.glob("*.pth")):
            count += 1
            if hook.is_symlink():
                failures.append(f"{hook}: symlink startup hooks are forbidden")
                continue
            try:
                content = hook.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                failures.append(f"{hook}: cannot inspect ({exc})")
                continue
            if hook.name == EDITABLE_HOOK:
                # Hatchling's editable path must point only at this checkout.
                expected = str((repo / "src").resolve()) + "\n"
            else:
                expected = ALLOWED_CONTENT.get(hook.name)
            if expected is None:
                failures.append(f"{hook}: not in the reviewed allow-list")
            elif content.removesuffix("\n") not in {
                variant.removesuffix("\n")
                for variant in (expected, *REVIEWED_CONTENT_VARIANTS.get(hook.name, ()))
            }:
                failures.append(f"{hook}: content differs from the reviewed allow-list")
    return count, failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--venv", type=Path, default=REPO / ".venv")
    args = parser.parse_args()
    if not sys.flags.no_site:
        parser.error("Use python -S: checking after startup hooks execute is too late")
    count, failures = inspect_environment(args.venv.resolve())
    for failure in failures:
        print(f"FAIL: {failure}", file=sys.stderr)
    if failures:
        return 1
    print(f"PASS: {count} .pth file(s) match the reviewed allow-list")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

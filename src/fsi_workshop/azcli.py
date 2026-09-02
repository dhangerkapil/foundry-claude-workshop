"""Thin Azure CLI wrapper shared by the preflight and the labs.

Exists so that management-plane reads behave identically everywhere. Two details
matter enough to centralise:

* On Windows the executable is ``az.cmd``, not ``az``. ``subprocess`` with
  ``shell=False`` will not find ``az`` on PATH, so a naive call fails with
  ``FileNotFoundError`` and looks like "Azure CLI not installed" when it is.
  ``shutil.which`` resolves the real name.
* ``shell=True`` would fix that too, but it would interpolate arguments through
  the shell. Resource names and filters come from configuration, so that is an
  injection surface for no benefit.

REJECTED: the azure-mgmt-* SDKs for these reads, because they would add several
management-plane packages to a workshop whose point is the data plane, and
because the Azure CLI is already a documented prerequisite for sign-in.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Any

DEFAULT_TIMEOUT_SECONDS = 90


def az_json(*args: str, timeout: int = DEFAULT_TIMEOUT_SECONDS) -> tuple[bool, Any]:
    """Run an ``az`` command with JSON output.

    Returns ``(ok, payload)``. On success ``payload`` is the parsed JSON, or the
    raw text when the command returned something that is not JSON. On failure
    ``payload`` is the error text, which callers surface verbatim - a truncated
    Azure error is much harder to act on than a long one.
    """
    exe = shutil.which("az") or shutil.which("az.cmd")
    if not exe:
        return False, "Azure CLI not found on PATH"
    try:
        proc = subprocess.run(  # noqa: S603 - resolved executable, no shell
            [exe, *args, "--output", "json"],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"az {' '.join(args)} timed out after {timeout}s"
    if proc.returncode != 0:
        return False, (proc.stderr or proc.stdout).strip()
    try:
        return True, json.loads(proc.stdout or "null")
    except json.JSONDecodeError:
        return True, proc.stdout.strip()

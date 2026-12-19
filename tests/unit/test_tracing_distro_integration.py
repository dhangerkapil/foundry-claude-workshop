"""Verify real Microsoft distro wiring without network or global state leakage."""

import os
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import pytest


def test_actual_microsoft_distro_owns_provider_and_explicit_entra_processor():
    for package in (
        "microsoft-opentelemetry", "azure-monitor-opentelemetry-exporter",
        "opentelemetry-sdk", "opentelemetry-instrumentation-anthropic",
    ):
        try:
            version(package)
        except PackageNotFoundError:
            pytest.skip(f"Install the workshop telemetry extra to verify {package}")
    root = Path(__file__).resolve().parents[2]
    environment = os.environ.copy()
    environment["PYTHONNOUSERSITE"] = "1"
    environment.pop("FSIWS_T19_HARD_TEST_DEADLINE", None)
    # The executable and script are fixed repository paths, with no shell input.
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-u", str(root / "tests/support/check_tracing_distro.py")],
        cwd=root, env=environment, capture_output=True, text=True, timeout=90, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert '"status": "succeeded"' in result.stdout
    assert '"network_attempts": 0' in result.stdout
    assert '"credential_calls": 0' in result.stdout

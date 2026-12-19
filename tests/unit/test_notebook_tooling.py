import sys
from types import ModuleType
from unittest.mock import Mock

import pytest

from fsi_workshop import cli


@pytest.fixture(autouse=True)
def isolated_local_tooling(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the preflight matrix independent of installed SDKs and CLIs."""
    anthropic = ModuleType("anthropic")
    monkeypatch.setattr(anthropic, "__version__", "2.18.0", raising=False)
    azure = ModuleType("azure")
    identity = ModuleType("azure.identity")
    monkeypatch.setattr(identity, "__version__", "1.27.1", raising=False)
    monkeypatch.setattr(azure, "identity", identity, raising=False)
    monkeypatch.setitem(sys.modules, "anthropic", anthropic)
    monkeypatch.setitem(sys.modules, "azure", azure)
    monkeypatch.setitem(sys.modules, "azure.identity", identity)
    monkeypatch.setattr(cli.shutil, "which", lambda _name: None)
    monkeypatch.setattr(
        cli.subprocess,
        "run",
        Mock(side_effect=AssertionError("Local notebook checks must not invoke a CLI")),
    )


@pytest.mark.parametrize(
    ("kernel", "servers", "kernel_status", "server_status", "report_ok"),
    [
        pytest.param(True, (), cli.Status.PASS, cli.Status.WARN, True, id="vscode-kernel"),
        pytest.param(False, (), cli.Status.FAIL, cli.Status.FAIL, False, id="no-notebook-tools"),
        pytest.param(True, ("jupyterlab",), cli.Status.PASS, cli.Status.PASS, True, id="jupyterlab"),
        pytest.param(True, ("notebook",), cli.Status.PASS, cli.Status.PASS, True, id="notebook"),
        pytest.param(
            True, ("jupyterlab", "notebook"), cli.Status.PASS, cli.Status.PASS, True,
            id="both-servers",
        ),
        pytest.param(
            False, ("jupyterlab",), cli.Status.FAIL, cli.Status.PASS, False,
            id="jupyterlab-without-kernel",
        ),
        pytest.param(
            False, ("notebook",), cli.Status.FAIL, cli.Status.PASS, False,
            id="notebook-without-kernel",
        ),
        pytest.param(
            False, ("jupyterlab", "notebook"), cli.Status.FAIL, cli.Status.PASS, False,
            id="both-servers-without-kernel",
        ),
    ],
)
def test_notebook_tooling_matrix(
    monkeypatch: pytest.MonkeyPatch,
    kernel: bool,
    servers: tuple[str, ...],
    kernel_status: cli.Status,
    server_status: cli.Status,
    report_ok: bool,
) -> None:
    installed = set(servers) | ({"ipykernel"} if kernel else set())
    monkeypatch.setattr(
        cli.importlib.util, "find_spec", lambda name: object() if name in installed else None,
    )
    report = cli.Report()

    cli.check_local_tooling(report)

    checks = {check.name: check for check in report.checks}
    assert checks["Jupyter kernel (ipykernel)"].status is kernel_status
    assert checks["Notebook server"].status is server_status
    assert report.ok is report_ok
    if not kernel:
        assert "uv sync --locked --python 3.13 --extra notebooks" in checks[
            "Jupyter kernel (ipykernel)"
        ].remediation
    if kernel and not servers:
        # WARN remediation is not printed by Report.render; the visible detail
        # must explain the supported editor route and its kernel selection.
        assert "ms-toolsai.jupyter" in checks["Notebook server"].detail
        assert ".venv kernel" in checks["Notebook server"].detail


@pytest.mark.parametrize("kernel", [True, False], ids=["kernel-only", "no-kernel"])
def test_missing_server_explains_both_notebook_interfaces(
    monkeypatch: pytest.MonkeyPatch, kernel: bool,
) -> None:
    monkeypatch.setattr(
        cli.importlib.util,
        "find_spec",
        lambda name: object() if kernel and name == "ipykernel" else None,
    )
    report = cli.Report()

    cli.check_local_tooling(report)

    server = next(check for check in report.checks if check.name == "Notebook server")
    assert "VS Code Jupyter (ms-toolsai.jupyter)" in server.remediation
    assert "optional browser UI: uv pip install jupyterlab" in server.remediation
    assert ".venv" in server.remediation

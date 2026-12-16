"""Kernel startup and cell execution are independent bounded waits."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from scripts import run_notebooks


def test_explicit_startup_wait_reaches_kernel_client(monkeypatch, tmp_path):
    import nbclient
    import nbformat

    notebook = SimpleNamespace()
    factory = Mock()
    monkeypatch.setattr(nbformat, "read", Mock(return_value=notebook))
    writer = Mock()
    monkeypatch.setattr(nbformat, "write", writer)
    monkeypatch.setattr(nbclient, "NotebookClient", factory)
    monkeypatch.setattr(run_notebooks, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(run_notebooks, "OUT_DIR", tmp_path / "executed")
    ok, error, _ = run_notebooks.run_one(tmp_path / "lesson.ipynb", 480, 240)
    assert ok and not error
    assert factory.call_args.kwargs["startup_timeout"] == 240
    assert factory.call_args.kwargs["timeout"] == 480
    factory.return_value.execute.assert_called_once()
    writer.assert_called_once_with(notebook, tmp_path / "executed" / "lesson.ipynb")


@pytest.mark.parametrize("invalid", [0, -1, 601, True, 1.5, "240"])
def test_invalid_startup_wait_fails_before_launch(invalid, tmp_path):
    with pytest.raises(ValueError, match="1 to 600"):
        run_notebooks.run_one(tmp_path / "absent.ipynb", 480, invalid)

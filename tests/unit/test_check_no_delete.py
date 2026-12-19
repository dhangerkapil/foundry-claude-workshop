"""Mutation examples for the no-delete guard, without running destructive code."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

from check_no_delete import executable_source, python_sources, scan_source  # noqa: E402


@pytest.mark.parametrize("source", [
    'client.agents.delete("example")',
    'client.agents.delete_version("example", force=True)',
    'client.toolboxes.delete("example")',
    'client.skills.delete("example")',
    'search.delete_index("example")',
    'search.delete_documents(documents=[])',
    'client.memory_stores.begin_delete("example")',
    'client.memory.delete_memory("example")',
    'client.evaluations.delete("example")',
    'client.routines.delete("example")',
    'client.connections.delete("example")',
    'client.accounts.begin_delete_account("example")',
    'client.accounts.purge_deleted("example")',
    'client.purge("example")',
    'delete_custom_resource("example")',
    'from sdk import delete_agent as remove_agent\nremove_agent("example")',
    'remove_agent = client.agents.delete\nremove_agent("example")',
    'getattr(client.agents, "delete")("example")',
    'httpx.delete(url)',
    'requests.request("DELETE", url)',
    'session.request(\n    method="DELETE",\n    url=url,\n)',
    'client.build_request("DELETE", url)',
    'HttpRequest("DELETE", url)',
    'urllib.request.Request(url, method="DELETE")',
    'requests.Request("DELETE", url)',
    'method = "DELETE"\nsession.request(method, url)',
    'method: str = "DELETE"\nsession.request(method, url)',
    'session.request("DE" + "LETE", url)',
    'session.request(f"DELETE", url)',
    'session.request(method=HTTPMethod.DELETE, url=url)',
    'session.request(method="delete", url=url)',
    'session.request(**{"method": "DELETE", "url": url})',
    'def cleanup(method="DELETE"):\n    session.request(method, url)',
])
def test_destructive_call_shapes_are_rejected(source: str) -> None:
    assert scan_source(source)


@pytest.mark.parametrize("source", [
    '# client.agents.delete("example")\nclient.agents.get("example")',
    '"""Cleanup example: requests.request(method="DELETE", url=url)."""',
    'instruction = \'client.memory.delete("example")\'',
    'print("DELETE")',
    'session.request(method="GET", url=url)',
    'session.request("POST", url)',
    'client.list_deleted_accounts()',
    'items.remove("example")',
])
def test_comments_prose_and_nondestructive_calls_are_not_flags(source: str) -> None:
    assert not scan_source(source)


def test_local_cleanup_exception_does_not_allow_cloud_calls() -> None:
    source = '''import shutil
def cmd_cleanup(args):
    shutil.rmtree(target, ignore_errors=True)
    client.agents.delete("example")
'''
    hits = scan_source(source, "src/fsi_workshop/cli.py")
    assert [(hit.line, hit.call) for hit in hits] == [(4, "client.agents.delete")]


@pytest.mark.parametrize(("path", "scope"), [
    ("src/fsi_workshop/cli.py", "some_other_function"),
    ("scripts/surprise.py", "cmd_cleanup"),
])
def test_unreviewed_local_cleanup_is_rejected(path: str, scope: str) -> None:
    assert scan_source(f"import shutil\ndef {scope}():\n    shutil.rmtree(target)", path)


def test_imported_local_cleanup_alias_keeps_its_exact_allow_list_identity() -> None:
    source = "from shutil import rmtree as remove_tree\ndef cmd_cleanup():\n    remove_tree(target)"
    assert not scan_source(source, "src/fsi_workshop/cli.py")
    assert scan_source(source, "scripts/surprise.py")


def test_notebook_specs_ignore_prose_and_preserve_original_lines(tmp_path: Path) -> None:
    path = tmp_path / "notebooks_src" / "10-example" / "37-example.py"
    path.parent.mkdir(parents=True)
    path.write_text('#%% md\nclient.agents.delete("prose")\n#%% code\n'
                    'await client.agents.delete("executable")\n#%% md\n'
                    'requests.request("DELETE", url)\n', encoding="utf-8")
    hits = scan_source(executable_source(path))
    assert [(hit.line, hit.call) for hit in hits] == [(4, "client.agents.delete")]


def test_scanner_covers_itself_tests_and_all_four_source_roots() -> None:
    paths = {path.relative_to(REPO).as_posix() for path in python_sources()}
    assert "scripts/check_no_delete.py" in paths
    assert "tests/contract/test_no_delete_policy.py" in paths
    assert "tests/unit/test_check_no_delete.py" in paths
    assert {path.split("/")[0] for path in paths} == {"src", "scripts", "notebooks_src", "tests"}


def test_invalid_python_fails_closed() -> None:
    with pytest.raises(SyntaxError):
        scan_source("client.agents.delete(")


@pytest.mark.parametrize("source", [
    'drop = client.agents.delete\nclass Demo:\n    drop = print\ndrop("resource")',
    'drop = client.agents.delete\nclass Demo:\n    drop = print\n    def run(self):\n        drop("resource")',
    'drop = client.agents.delete\ndef redefine():\n    drop = print\ndrop("resource")',
    'def cleanup(drop=client.agents.delete):\n    drop("resource")',
    'def cleanup(*, drop=client.agents.delete):\n    drop("resource")',
    'from sdk import delete_agent as drop\ndef f(drop=drop("resource")):\n    return drop',
    'drop = client.agents.delete\nclass Demo:\n    def run(self, drop=drop("resource")):\n        pass',
    'drop = client.agents.delete\nif dry_run:\n    drop = print\ndrop("resource")',
    'if dry_run:\n    drop = print\nelse:\n    drop = client.agents.delete\ndrop("resource")',
    'drop = print if dry_run else client.agents.delete\ndrop("resource")',
    'verb = "DELETE"\nif dry_run:\n    verb = "GET"\nclient.request(verb, url)',
    'verb = "GET" if dry_run else "DELETE"\nclient.request(verb, url)',
    'options = {"method": "DELETE", "url": url}\nclient.request(**options)',
    'options = {"method": "DELETE"}\nif dry_run:\n    options = {"method": "GET"}\nclient.request(**options)',
    'options = {"method": "DELETE"}\ncopy = options\nclient.request(**copy)',
    'def cleanup(**kwargs):\n    options = {"method": "DELETE"}\n    client.request(**options)',
    'from requests import Request as R\nR("DELETE", url)',
    'from azure.core.rest import HttpRequest as R\nR("DELETE", url)',
    'drop = client.agents.delete\nclass Demo:\n    drop = print\n    run = lambda self: drop("resource")',
    'cleanup = lambda drop=client.agents.delete: drop("resource")',
    'def cleanup(*args: client.agents.delete("resource")):\n    pass',
])
def test_alias_alternatives_and_definition_scopes_keep_destructive_calls(source: str) -> None:
    assert scan_source(source)


@pytest.mark.parametrize("source", [
    'drop = print\nclass Demo:\n    drop = client.agents.delete\ndrop("resource")',
    'drop = print\nclass Demo:\n    drop = client.agents.delete\n    def run(self):\n        drop("resource")',
    'drop = print\ndef redefine():\n    drop = client.agents.delete\ndrop("resource")',
    'drop = client.agents.delete\ndef caller(drop):\n    drop("resource")',
    'verb = "DELETE"\ndef caller(verb):\n    client.request(verb, url)',
    'verb = "DELETE"\nverb = "GET"\nclient.request(verb, url)',
    'drop = client.agents.delete\ndef drop():\n    return None\ndrop()',
    'options = {"method": "DELETE"}\noptions = {"method": "GET"}\nclient.request(**options)',
    'options = {"method": "DELETE"}\ndef caller(options):\n    client.request(**options)',
    'drop = client.agents.delete\nclass Demo:\n    drop = print\n    def run(self, callback=drop):\n        callback("resource")',
    'drop = print\nclass Demo:\n    drop = client.agents.delete\n    run = lambda self: drop("resource")',
])
def test_local_bindings_and_unconditional_reassignment_do_not_leak(source: str) -> None:
    assert not scan_source(source)


@pytest.mark.parametrize("source", [
    'if dry_run:\n    delete_agent = print\ndelete_agent("resource")',
    'delete_agent = print\ndelete_agent("resource")',
    'purge_local = print\npurge_local("resource")',
    'begin_delete_connection = print\nbegin_delete_connection("resource")',
])
def test_destructive_spelling_is_not_hidden_by_alias_reassignment(source: str) -> None:
    assert scan_source(source)

from pathlib import Path

from fsi_workshop.agent_sdk_demos import find_claude_cli


def test_claude_cli_discovery_never_returns_a_directory() -> None:
    resolved = find_claude_cli()
    assert resolved is None or Path(resolved).is_file()

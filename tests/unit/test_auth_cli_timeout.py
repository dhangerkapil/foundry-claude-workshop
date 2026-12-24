"""The configurable CLI timeout validates before creating the credential chain."""

from unittest.mock import Mock

import pytest

from fsi_workshop import auth


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, 180), ("300", 300), ("10", 10), ("600", 600),
     ("", None), ("slow", None), ("1.5", None), ("0", None),
     ("9", None), ("601", None), ("-10", None)],
)
def test_cli_timeout_default_override_and_invalid(monkeypatch, value, expected):
    monkeypatch.delenv("AZURE_SUBSCRIPTION_ID", raising=False)
    monkeypatch.setenv("AZURE_TENANT_ID", "unit-test-tenant")
    if value is None:
        monkeypatch.delenv("WORKSHOP_AZURE_CLI_TIMEOUT", raising=False)
    else:
        monkeypatch.setenv("WORKSHOP_AZURE_CLI_TIMEOUT", value)
    cli = Mock()
    default = Mock()
    chain = Mock()
    monkeypatch.setattr(auth, "AzureCliCredential", cli)
    monkeypatch.setattr(auth, "DefaultAzureCredential", default)
    monkeypatch.setattr(auth, "ChainedTokenCredential", chain)
    if expected is None:
        with pytest.raises(ValueError, match="WORKSHOP_AZURE_CLI_TIMEOUT.*10 to 600"):
            auth.get_credential()
        cli.assert_not_called()
        default.assert_not_called()
        chain.assert_not_called()
    else:
        assert auth.get_credential() is chain.return_value
        cli.assert_called_once_with(tenant_id="unit-test-tenant", process_timeout=expected)
        default.assert_called_once_with(exclude_interactive_browser_credential=True)
        chain.assert_called_once_with(cli.return_value, default.return_value)


@pytest.fixture(autouse=True)
def clear_credential():
    auth._credential.cache_clear()
    yield
    auth._credential.cache_clear()


def test_configured_cli_pins_subscription_and_rechecks_on_tenant_change(monkeypatch):
    account = {"id": "SUB", "tenantId": "tenant", "state": "Enabled"}
    lookup = Mock(return_value=(True, account))
    cli, default = Mock(), Mock()
    monkeypatch.setattr(auth, "az_json", lookup)
    monkeypatch.setattr(auth, "AzureCliCredential", cli)
    monkeypatch.setattr(auth, "DefaultAzureCredential", default)
    monkeypatch.setenv("AZURE_SUBSCRIPTION_ID", "sub")
    monkeypatch.setenv("AZURE_TENANT_ID", "TENANT")
    monkeypatch.setenv("WORKSHOP_AZURE_CLI_TIMEOUT", "90")
    first = auth.get_credential()
    assert auth.get_credential() is first
    lookup.assert_called_once_with("account", "show", "--subscription", "sub", timeout=90)
    cli.assert_called_once_with(subscription="sub", process_timeout=90)
    monkeypatch.setenv("AZURE_TENANT_ID", "different")
    with pytest.raises(ValueError, match="tenant"):
        auth.get_credential()
    default.assert_not_called()


def test_preflight_never_prints_a_token_prefix():
    assert "abcd" not in auth.redact_token("abcd-not-a-credential")

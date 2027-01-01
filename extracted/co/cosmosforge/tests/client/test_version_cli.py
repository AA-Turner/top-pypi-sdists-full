from typer.testing import CliRunner

from cosmosforge.client import cli


def test_version_uses_installed_distribution(monkeypatch):
    monkeypatch.setattr(cli, "version", lambda name: "0.4.19")
    result = CliRunner().invoke(cli.app, ["--version"])
    assert result.exit_code == 0
    assert result.output.strip() == "cf 0.4.19"


def test_version_does_not_require_server_config(monkeypatch):
    monkeypatch.setattr(cli, "load_config", lambda: 1 / 0)
    result = CliRunner().invoke(cli.app, ["--version"])
    assert result.exit_code == 0
    assert result.output.startswith("cf ")

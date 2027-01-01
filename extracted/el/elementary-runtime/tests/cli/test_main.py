import logging
from pathlib import Path

import pytest

from elementary_runtime import __version__
from elementary_runtime.cli.exit_codes import ExitCode
from elementary_runtime.cli.instance_id import POD_NAME_ENV
from elementary_runtime.cli.main import (
    CONFIG_ENV,
    DEFAULT_CONFIG_PATH,
    INSTANCE_ID_ENV,
    LOG_LEVEL_ENV,
    main,
)
from elementary_runtime.config.runtime import RuntimeConfig
from elementary_runtime.coordinator.errors import CoordinatorError
from elementary_runtime.protocol.enums import (
    ConnectionErrorCode,
    ConnectionHealth,
    RuntimeStopReason,
)
from elementary_runtime.protocol.instances import ConnectionReport

from .factory import Factory


def test_version_prints_the_package_version(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as caught:
        main(["--version"])
    assert caught.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_command_is_required() -> None:
    with pytest.raises(SystemExit) as caught:
        main([])
    assert caught.value.code == ExitCode.USAGE


def test_validate_prints_the_instance_and_hides_secrets(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config_path = Factory.write_config(tmp_path)
    assert main(["validate", "--config", str(config_path)]) == ExitCode.OK
    captured = capsys.readouterr()
    assert f"instance_id: host:{Factory.HOSTNAME}" in captured.out
    assert f"connection: {Factory.CONNECTION_ID} snowflake" in captured.out
    assert Factory.TOKEN not in captured.out
    assert Factory.TOKEN not in captured.err
    assert Factory.PASSWORD not in captured.out
    assert Factory.PASSWORD not in captured.err


def test_instance_id_flag_overrides_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(INSTANCE_ID_ENV, "from-env")
    config_path = Factory.write_config(tmp_path)
    code = main(
        ["validate", "--config", str(config_path), "--instance-id", "from-flag"]
    )
    assert code == ExitCode.OK
    assert "instance_id: from-flag" in capsys.readouterr().out


def test_instance_id_env_overrides_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(INSTANCE_ID_ENV, "from-env")
    config_path = Factory.write_config(tmp_path)
    assert main(["validate", "--config", str(config_path)]) == ExitCode.OK
    output = capsys.readouterr().out
    assert "instance_id: from-env" in output
    assert Factory.HOSTNAME not in output


def test_config_env_is_the_default_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    config_path = Factory.write_config(tmp_path)
    monkeypatch.setenv(CONFIG_ENV, str(config_path))
    assert main(["validate"]) == ExitCode.OK
    assert "instance_id:" in capsys.readouterr().out


def test_config_flag_overrides_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_path = Factory.write_config(tmp_path)
    monkeypatch.setenv(CONFIG_ENV, str(tmp_path / "missing.yml"))
    assert main(["validate", "--config", str(config_path)]) == ExitCode.OK


def test_missing_config_is_a_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["validate"]) == ExitCode.USAGE
    assert DEFAULT_CONFIG_PATH in capsys.readouterr().err


def test_invalid_config_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config_path = tmp_path / "runtime.yml"
    config_path.write_text("version: 1\n", encoding="utf-8")
    assert main(["validate", "--config", str(config_path)]) == ExitCode.USAGE
    assert Factory.TOKEN not in capsys.readouterr().err


def test_log_level_flag_overrides_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(LOG_LEVEL_ENV, "DEBUG")
    config_path = Factory.write_config(tmp_path)
    assert (
        main(["validate", "--config", str(config_path), "--log-level", "error"])
        == ExitCode.OK
    )
    assert logging.getLogger().level == logging.ERROR


def test_log_level_env_configures_the_root_logger(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(LOG_LEVEL_ENV, "debug")
    config_path = Factory.write_config(tmp_path)
    assert main(["validate", "--config", str(config_path)]) == ExitCode.OK
    assert logging.getLogger().level == logging.DEBUG


def test_invalid_log_level_is_a_usage_error(tmp_path: Path) -> None:
    config_path = Factory.write_config(tmp_path)
    with pytest.raises(SystemExit) as caught:
        main(["validate", "--config", str(config_path), "--log-level", "verbose"])
    assert caught.value.code == ExitCode.USAGE


def test_invalid_log_level_env_is_a_usage_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(LOG_LEVEL_ENV, "verbose")
    config_path = Factory.write_config(tmp_path)
    with pytest.raises(SystemExit) as caught:
        main(["validate", "--config", str(config_path)])
    assert caught.value.code == ExitCode.USAGE
    assert "log level" in capsys.readouterr().err


def test_pod_name_is_printed_when_display_name_is_unset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(POD_NAME_ENV, Factory.POD_NAME)
    config_path = Factory.write_config(tmp_path)
    assert main(["validate", "--config", str(config_path)]) == ExitCode.OK
    assert f"display_name: {Factory.POD_NAME}" in capsys.readouterr().out


def test_check_connections_prints_health(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    async def fake_check(clients: object, timeout: float) -> list[ConnectionReport]:
        del clients, timeout
        return [
            ConnectionReport(
                warehouse_connection_id=Factory.CONNECTION_ID,
                health=ConnectionHealth.UNHEALTHY,
                observed_warehouse_identity=None,
                error_code=ConnectionErrorCode.QUERY_FAILED,
            )
        ]

    monkeypatch.setattr(
        "elementary_runtime.cli.main.check_connections",
        fake_check,
    )
    config_path = Factory.write_config(tmp_path)
    code = main(["validate", "--config", str(config_path), "--check-connections"])
    assert code == ExitCode.OK
    captured = capsys.readouterr()
    assert (
        f"connection: {Factory.CONNECTION_ID} snowflake unhealthy query_failed"
        in captured.out
    )
    assert Factory.TOKEN not in captured.out
    assert Factory.PASSWORD not in captured.out


def test_graceful_stop_exits_ok(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _patch_run(monkeypatch, RuntimeStopReason.GRACEFUL)
    config_path = Factory.write_config(tmp_path)
    assert main(["run", "--config", str(config_path)]) == ExitCode.OK


def test_drain_timeout_exits_with_drain_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _patch_run(monkeypatch, RuntimeStopReason.DRAIN_TIMEOUT)
    config_path = Factory.write_config(tmp_path)
    assert main(["run", "--config", str(config_path)]) == ExitCode.DRAIN_TIMEOUT


def test_coordinator_error_exits_with_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    async def fail(config: RuntimeConfig, instance_id: str) -> RuntimeStopReason:
        del config, instance_id
        raise CoordinatorError("request failed with status 401")

    monkeypatch.setattr("elementary_runtime.cli.main.run_runtime", fail)
    config_path = Factory.write_config(tmp_path)
    assert main(["run", "--config", str(config_path)]) == ExitCode.FAILURE
    captured = capsys.readouterr().err
    assert "request failed with status 401" in captured
    assert "Traceback" not in captured


def test_unexpected_error_logs_frames_without_the_message(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    async def fail(config: RuntimeConfig, instance_id: str) -> RuntimeStopReason:
        del config, instance_id
        detail = "select secret_column from customers"
        raise RuntimeError(detail)

    monkeypatch.setattr("elementary_runtime.cli.main.run_runtime", fail)
    config_path = Factory.write_config(tmp_path)
    assert main(["run", "--config", str(config_path)]) == ExitCode.FAILURE
    captured = capsys.readouterr().err
    assert "RuntimeError" in captured
    assert 'File "' in captured
    assert "secret_column" not in captured


def test_invalid_generated_instance_id_is_a_usage_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        "elementary_runtime.cli.instance_id.socket.gethostname",
        lambda: "not a host",
    )
    config_path = Factory.write_config(tmp_path)
    assert main(["validate", "--config", str(config_path)]) == ExitCode.USAGE
    assert "instance id" in capsys.readouterr().err


def _patch_run(monkeypatch: pytest.MonkeyPatch, reason: RuntimeStopReason) -> None:
    async def succeed(config: RuntimeConfig, instance_id: str) -> RuntimeStopReason:
        del config, instance_id
        return reason

    monkeypatch.setattr("elementary_runtime.cli.main.run_runtime", succeed)

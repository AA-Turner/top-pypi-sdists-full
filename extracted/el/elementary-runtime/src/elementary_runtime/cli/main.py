import argparse
import asyncio
import logging
import os
import sys
import traceback
from typing import assert_never

from elementary_runtime import __version__
from elementary_runtime.cli.errors import CliError
from elementary_runtime.cli.exit_codes import ExitCode
from elementary_runtime.cli.instance_id import (
    apply_pod_display_name,
    resolve_instance_id,
)
from elementary_runtime.cli.logging import configure_logging, parse_log_level
from elementary_runtime.cli.run import run_runtime
from elementary_runtime.config.errors import ConfigError
from elementary_runtime.config.runtime import RuntimeConfig
from elementary_runtime.coordinator.errors import CoordinatorError
from elementary_runtime.coordinator.orchestrator.config import OrchestratorConfig
from elementary_runtime.coordinator.orchestrator.connections import check_connections
from elementary_runtime.protocol.base import InstanceId
from elementary_runtime.protocol.enums import RuntimeStopReason
from elementary_runtime.protocol.instances import ConnectionReport
from elementary_runtime.warehouses.registry import WarehouseClientRegistry

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_PATH = "/etc/elementary-runtime/config.yml"
CONFIG_ENV = "ELEMENTARY_RUNTIME_CONFIG"
INSTANCE_ID_ENV = "ELEMENTARY_RUNTIME_INSTANCE_ID"
LOG_LEVEL_ENV = "ELEMENTARY_RUNTIME_LOG_LEVEL"


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parse_args(argv)
        configure_logging(parse_log_level(args.log_level))
        return _execute(args)
    except (ConfigError, CliError) as error:
        _report_error(error)
        return ExitCode.USAGE
    except CoordinatorError as error:
        _report_error(error)
        return ExitCode.FAILURE
    except asyncio.CancelledError:
        logger.warning("stop requested again, exiting")
        return ExitCode.FAILURE
    except Exception as error:
        # The message can contain SQL or row values. The frames cannot.
        logger.error(
            "runtime failed with %s\n%s",
            type(error).__name__,
            "".join(traceback.format_tb(error.__traceback__)),
        )
        return ExitCode.FAILURE


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--config",
        default=os.environ.get(CONFIG_ENV, DEFAULT_CONFIG_PATH),
        help=(
            f"configuration file (env: {CONFIG_ENV}, default: {DEFAULT_CONFIG_PATH})"
        ),
    )
    common.add_argument(
        "--instance-id",
        default=_get_default_instance_id(),
        help=f"stable instance id (env: {INSTANCE_ID_ENV})",
    )
    common.add_argument(
        "--log-level",
        default=os.environ.get(LOG_LEVEL_ENV, "INFO"),
        type=_parse_log_level_arg,
        help=f"root log level (env: {LOG_LEVEL_ENV}, default: INFO)",
    )

    parser = argparse.ArgumentParser(prog="elementary-runtime")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run", parents=[common], help="run until stopped")
    validate = commands.add_parser(
        "validate",
        parents=[common],
        help="load the configuration and print the instance id",
    )
    validate.add_argument(
        "--check-connections",
        action="store_true",
        help="check each warehouse connection and print its health",
    )
    return parser.parse_args(argv)


def _execute(args: argparse.Namespace) -> int:
    config = apply_pod_display_name(RuntimeConfig.from_yaml(args.config))
    instance_id = resolve_instance_id(config.instance, args.instance_id)
    if args.command == "validate":
        _print_validation(
            config,
            instance_id,
            check=bool(args.check_connections),
        )
        return ExitCode.OK
    if args.command == "run":
        reason = asyncio.run(run_runtime(config, instance_id))
        return _get_exit_code(reason)
    raise CliError(f"unknown command {args.command}")


def _print_validation(
    config: RuntimeConfig, instance_id: InstanceId, *, check: bool
) -> None:
    print(f"instance_id: {instance_id}")
    if config.instance.display_name is not None:
        print(f"display_name: {config.instance.display_name}")
    reports: dict[str, ConnectionReport] | None = None
    if check:
        reports = {
            report.warehouse_connection_id: report
            for report in asyncio.run(_check_connections(config))
        }
    for connection in config.connections:
        line = (
            f"connection: {connection.warehouse_connection_id} {connection.type.value}"
        )
        if reports is not None:
            report = reports[connection.warehouse_connection_id]
            line = f"{line} {report.health.value}"
            if report.error_code is not None:
                line = f"{line} {report.error_code.value}"
        print(line)


async def _check_connections(config: RuntimeConfig) -> list[ConnectionReport]:
    timeout = OrchestratorConfig.from_runtime_config(
        config
    ).connection_check_timeout_seconds
    with WarehouseClientRegistry(config.connections) as warehouses:
        return await check_connections(warehouses, timeout)


def _get_exit_code(reason: RuntimeStopReason) -> ExitCode:
    logger.info("runtime stopped reason=%s", reason.value)
    if reason is RuntimeStopReason.GRACEFUL:
        return ExitCode.OK
    if reason is RuntimeStopReason.DRAIN_TIMEOUT:
        logger.error("in-flight work did not finish before the drain timeout")
        return ExitCode.DRAIN_TIMEOUT
    if reason is RuntimeStopReason.FAILED:
        return ExitCode.FAILURE
    assert_never(reason)


def _get_default_instance_id() -> str | None:
    value = os.environ.get(INSTANCE_ID_ENV)
    if value is None or not value.strip():
        return None
    return value


def _parse_log_level_arg(value: str) -> str:
    try:
        return parse_log_level(value)
    except CliError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def _report_error(error: Exception) -> None:
    if logging.getLogger().handlers:
        logger.error("%s", error)
        return
    print(error, file=sys.stderr)

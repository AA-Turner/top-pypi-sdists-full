import asyncio
import logging
import signal
from collections.abc import Iterator
from contextlib import contextmanager

import httpx

from elementary_runtime import __version__
from elementary_runtime.config.runtime import RuntimeConfig
from elementary_runtime.coordinator.http import HttpConfig
from elementary_runtime.coordinator.orchestrator.orchestrator import Orchestrator
from elementary_runtime.coordinator.telemetry import TelemetryClient, TelemetrySender
from elementary_runtime.protocol.base import InstanceId
from elementary_runtime.protocol.enums import (
    ExceptionComponent,
    ExceptionOperation,
    RuntimeStopReason,
)
from elementary_runtime.warehouses.registry import WarehouseClientRegistry

logger = logging.getLogger(__name__)

_STOP_SIGNALS = (signal.SIGTERM, signal.SIGINT)


async def run_runtime(
    config: RuntimeConfig, instance_id: InstanceId
) -> RuntimeStopReason:
    http_config = HttpConfig.from_cloud_config(config.cloud, instance_id)
    async with (
        httpx.AsyncClient() as http_client,
        TelemetrySender(TelemetryClient(http_config, http_client)) as telemetry,
    ):
        with WarehouseClientRegistry(config.connections) as warehouses:
            orchestrator = Orchestrator(
                config,
                instance_id,
                http_client=http_client,
                warehouses=warehouses,
                telemetry=telemetry,
            )
            with _install_stop_handlers(orchestrator):
                logger.info("runtime starting instance_id=%s", instance_id)
                telemetry.record_started(__version__)
                # Replaced when run() returns. An exception still closes the
                # lifecycle below, instead of leaving Cloud on "started".
                reason = RuntimeStopReason.FAILED
                try:
                    reason = await orchestrator.run()
                except Exception as exc:
                    # Redacted fields only. The message can contain SQL or
                    # row values.
                    telemetry.record_exception(
                        exc,
                        component=ExceptionComponent.COORDINATOR,
                        operation=ExceptionOperation.SHUTDOWN,
                    )
                    raise
                finally:
                    telemetry.record_stopped(reason)
                return reason


@contextmanager
def _install_stop_handlers(orchestrator: Orchestrator) -> Iterator[None]:
    loop = asyncio.get_running_loop()
    task = asyncio.current_task()
    requested = False

    def handle_stop() -> None:
        nonlocal requested
        if requested:
            logger.warning("stop requested again, cancelling")
            if task is not None:
                task.cancel()
            return
        requested = True
        logger.info("stop requested, draining in-flight work")
        orchestrator.request_stop()

    for caught in _STOP_SIGNALS:
        loop.add_signal_handler(caught, handle_stop)
    try:
        yield
    finally:
        for caught in _STOP_SIGNALS:
            loop.remove_signal_handler(caught)

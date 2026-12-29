import asyncio
import multiprocessing
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import assert_never

from opentelemetry.trace import get_current_span

from uncountable.core.environment import (
    get_job_shutdown_drain_secs,
    get_local_admin_server_port,
    get_queue_runner_startup_timeout_secs,
)
from uncountable.integration.db.connect import IntegrationDBService, create_db_engine
from uncountable.integration.entrypoint import main as cron_target
from uncountable.integration.ownership_lock import (
    IntegrationOwnership,
    OwnershipOutcome,
    hold_integration_ownership,
)
from uncountable.integration.queue_runner.command_server import (
    is_command_server_responsive,
)
from uncountable.integration.queue_runner.queue_runner import start_queue_runner
from uncountable.integration.queue_runner.types import (
    JOB_PROCESS_SHUTDOWN_MARGIN_SECS,
    QUEUE_RUNNER_SHUTDOWN_TIMEOUT_SECS,
    RESTART_EXIT_CODE,
)
from uncountable.integration.scan_profiles import load_profiles
from uncountable.integration.service_runner import (
    ServiceToStart,
    run_service,
    select_enabled_services,
)
from uncountable.integration.telemetry import Logger

SHUTDOWN_TIMEOUT_SECS = QUEUE_RUNNER_SHUTDOWN_TIMEOUT_SECS
CRON_SERVER_SHUTDOWN_TIMEOUT_SECS = 10
PROCESS_SHUTDOWN_POLL_INTERVAL_SECS = 1
PROCESS_SUPERVISION_INTERVAL_SECS = 1
MAX_QUEUE_RUNNER_HEALTH_CHECKS = 10
QUEUE_RUNNER_HEALTH_CHECK_DELAY_SECS = 1
QUEUE_RUNNER_LIVENESS_CHECK_INTERVAL_SECS = 60
MAX_FAILED_QUEUE_RUNNER_LIVENESS_CHECKS = 5
WEBHOOK_SERVER_GUNICORN_CONFIG = (
    "python:uncountable.integration.webhook_server.gunicorn_config"
)
WEBHOOK_SERVER_APP = "uncountable.integration.webhook_server.entrypoint:app"

AnyProcess = multiprocessing.Process | subprocess.Popen[bytes]


class ProcessName(StrEnum):
    QUEUE_RUNNER = "queue_runner"
    CRON_SERVER = "cron_server"
    WEBHOOK_SERVER = "webhook_server"


@dataclass(frozen=True, kw_only=True)
class CoreProcessKey:
    name: ProcessName

    @property
    def label(self) -> str:
        return self.name


@dataclass(frozen=True, kw_only=True)
class ServiceProcessKey:
    service_id: str

    @property
    def label(self) -> str:
        return f"service:{self.service_id}"


ProcessKey = CoreProcessKey | ServiceProcessKey


@dataclass(kw_only=True)
class ProcessInfo:
    key: ProcessKey
    process: AnyProcess

    @property
    def is_alive(self) -> bool:
        match self.process:
            case multiprocessing.Process():
                return self.process.is_alive()
            case subprocess.Popen():
                return self.process.poll() is None

    @property
    def pid(self) -> int | None:
        return self.process.pid

    @property
    def exitcode(self) -> int | None:
        match self.process:
            case multiprocessing.Process():
                return self.process.exitcode
            case subprocess.Popen():
                return self.process.poll()


@dataclass(kw_only=True)
class ProcessAlarmRestart:
    process: ProcessInfo


@dataclass(kw_only=True)
class ProcessAlarmShutdownAll:
    pass


ProcessAlarm = ProcessAlarmRestart | ProcessAlarmShutdownAll


async def _wait_for_process(
    logger: Logger, proc_info: ProcessInfo, timeout_secs: int
) -> bool:
    start = time.monotonic()
    while time.monotonic() - start < timeout_secs:
        if not proc_info.is_alive:
            logger.log_debug(f"{proc_info.key.label} shut down successfully")
            return True
        await asyncio.sleep(PROCESS_SHUTDOWN_POLL_INTERVAL_SECS)
    return False


async def _stop_cron_then_terminate_rest(
    *, logger: Logger, processes: dict[ProcessKey, ProcessInfo]
) -> list[ProcessInfo]:
    logger.log_debug("received shutdown command, shutting down sub-processes")

    cron_key = CoreProcessKey(name=ProcessName.CRON_SERVER)
    cron = processes.get(cron_key)
    if cron is not None and cron.is_alive:
        logger.log_debug("stopping cron_server first to prevent new job submissions")
        cron.process.terminate()
        if not await _wait_for_process(
            logger, cron, timeout_secs=CRON_SERVER_SHUTDOWN_TIMEOUT_SECS
        ):
            logger.log_warning("cron_server did not stop in time, killing")
            cron.process.kill()

    remaining = [p for key, p in processes.items() if key != cron_key]
    for proc_info in remaining:
        if proc_info.is_alive:
            proc_info.process.terminate()
    return remaining


async def _wait_for_processes_or_kill(
    *, logger: Logger, processes: list[ProcessInfo], timeout_secs: int
) -> None:
    shutdown_start = time.monotonic()
    still_living = [p for p in processes if p.is_alive]
    while time.monotonic() - shutdown_start < timeout_secs and len(still_living) > 0:
        logger.log_debug(
            "waiting for sub-processes to shut down",
            attributes={"still_living_processes": [p.key.label for p in still_living]},
        )
        still_living = [p for p in still_living if p.is_alive]
        await asyncio.sleep(PROCESS_SHUTDOWN_POLL_INTERVAL_SECS)

    for proc_info in still_living:
        logger.log_warning(
            f"{proc_info.key.label} failed to shut down after {timeout_secs} seconds, forcefully terminating"
        )
        proc_info.process.kill()


async def handle_shutdown(
    logger: Logger, processes: dict[ProcessKey, ProcessInfo]
) -> None:
    remaining = await _stop_cron_then_terminate_rest(logger=logger, processes=processes)
    await _wait_for_processes_or_kill(
        logger=logger, processes=remaining, timeout_secs=SHUTDOWN_TIMEOUT_SECS
    )


async def handle_shutdown_with_job_drain(
    *,
    logger: Logger,
    processes: dict[ProcessKey, ProcessInfo],
    drain_secs: int,
    ownership: IntegrationOwnership,
) -> None:
    remaining = await _stop_cron_then_terminate_rest(logger=logger, processes=processes)
    queue_runner_key = CoreProcessKey(name=ProcessName.QUEUE_RUNNER)
    await _wait_for_processes_or_kill(
        logger=logger,
        processes=[p for p in remaining if p.key != queue_runner_key],
        timeout_secs=SHUTDOWN_TIMEOUT_SECS,
    )
    ownership.release()
    match ownership.outcome:
        case OwnershipOutcome.ACQUIRED:
            logger.log_info(
                "released the integration ownership lock while the queue runner drains its running jobs"
            )
        case OwnershipOutcome.SHUTDOWN_REQUESTED:
            pass
        case _:
            assert_never(ownership.outcome)
    await _wait_for_processes_or_kill(
        logger=logger,
        processes=[p for p in remaining if p.key == queue_runner_key],
        timeout_secs=drain_secs + JOB_PROCESS_SHUTDOWN_MARGIN_SECS,
    )


async def _shut_down_owned_processes(
    *,
    logger: Logger,
    processes: dict[ProcessKey, ProcessInfo],
    ownership: IntegrationOwnership,
) -> None:
    drain_secs = get_job_shutdown_drain_secs()
    if drain_secs is None:
        await handle_shutdown(logger, processes)
        return
    await handle_shutdown_with_job_drain(
        logger=logger, processes=processes, drain_secs=drain_secs, ownership=ownership
    )


class DeadProcessOutcome(StrEnum):
    RESTART_REQUESTED = "restart_requested"
    RESTART_AFTER_CRASH = "restart_after_crash"
    SHUTDOWN_ALL = "shutdown_all"


def classify_dead_process(key: ProcessKey, exitcode: int | None) -> DeadProcessOutcome:
    if exitcode == RESTART_EXIT_CODE:
        return DeadProcessOutcome.RESTART_REQUESTED
    match key:
        case ServiceProcessKey():
            return DeadProcessOutcome.RESTART_AFTER_CRASH
        case CoreProcessKey():
            return DeadProcessOutcome.SHUTDOWN_ALL
        case _:
            assert_never(key)


def check_process_alarms(
    logger: Logger, processes: dict[ProcessKey, ProcessInfo]
) -> ProcessAlarm | None:
    for proc_info in processes.values():
        if proc_info.is_alive:
            continue
        outcome = classify_dead_process(proc_info.key, proc_info.exitcode)
        match outcome:
            case DeadProcessOutcome.RESTART_REQUESTED:
                logger.log_warning(
                    f"process {proc_info.key.label} requested restart! restarting"
                )
            case DeadProcessOutcome.RESTART_AFTER_CRASH:
                logger.log_error(
                    f"process {proc_info.key.label} exited unexpectedly with exit "
                    f"code {proc_info.exitcode}; cleaning up and restarting"
                )
            case DeadProcessOutcome.SHUTDOWN_ALL:
                logger.log_error(
                    f"process {proc_info.key.label} shut down unexpectedly! shutting "
                    f"down scheduler; exit code is {proc_info.exitcode}"
                )
                return ProcessAlarmShutdownAll()
            case _:
                assert_never(outcome)
        return ProcessAlarmRestart(process=proc_info)
    return None


async def _is_queue_runner_responsive() -> bool:
    local_admin_server_port = get_local_admin_server_port()
    num_attempts = 0
    while num_attempts < MAX_QUEUE_RUNNER_HEALTH_CHECKS:
        if await asyncio.to_thread(
            is_command_server_responsive, port=local_admin_server_port
        ):
            return True
        num_attempts += 1
        await asyncio.sleep(QUEUE_RUNNER_HEALTH_CHECK_DELAY_SECS)
    return False


@dataclass(kw_only=True)
class QueueRunnerLivenessMonitor:
    last_check_at: float = field(default_factory=time.monotonic)
    failed_checks: int = 0

    async def get_alarm(
        self, *, logger: Logger, queue_runner: ProcessInfo
    ) -> ProcessAlarm | None:
        if (
            time.monotonic() - self.last_check_at
            < QUEUE_RUNNER_LIVENESS_CHECK_INTERVAL_SECS
        ):
            return None
        if await _is_queue_runner_responsive() or not queue_runner.is_alive:
            self.failed_checks = 0
        else:
            self.failed_checks += 1
            logger.log_warning(
                f"{ProcessName.QUEUE_RUNNER} failed liveness check "
                f"{self.failed_checks} of {MAX_FAILED_QUEUE_RUNNER_LIVENESS_CHECKS}"
            )
        self.last_check_at = time.monotonic()
        if self.failed_checks < MAX_FAILED_QUEUE_RUNNER_LIVENESS_CHECKS:
            return None
        logger.log_error(
            f"{ProcessName.QUEUE_RUNNER} stopped responding to health checks! "
            "shutting down scheduler"
        )
        return ProcessAlarmShutdownAll()


async def _wait_queue_runner_online(
    *, queue_runner: ProcessInfo, is_shutdown_requested: Callable[[], bool]
) -> None:
    local_admin_server_port = get_local_admin_server_port()
    queue_runner_startup_timeout_secs = get_queue_runner_startup_timeout_secs()
    started_at = time.monotonic()
    while time.monotonic() - started_at < queue_runner_startup_timeout_secs:
        if is_shutdown_requested():
            return
        if not queue_runner.is_alive:
            raise RuntimeError(
                "queue runner exited before coming online; "
                f"exit code is {queue_runner.exitcode}"
            )
        if await asyncio.to_thread(
            is_command_server_responsive, port=local_admin_server_port
        ):
            return
        await asyncio.sleep(QUEUE_RUNNER_HEALTH_CHECK_DELAY_SECS)
    raise RuntimeError(
        "queue runner failed to come online after "
        f"{queue_runner_startup_timeout_secs} seconds"
    )


async def _monitor_queue_runner_liveness(
    *,
    logger: Logger,
    queue_runner: ProcessInfo,
    is_shutdown_requested: Callable[[], bool],
) -> ProcessAlarm | None:
    monitor = QueueRunnerLivenessMonitor()
    while not is_shutdown_requested():
        process_alarm = await monitor.get_alarm(
            logger=logger, queue_runner=queue_runner
        )
        if process_alarm is not None:
            return process_alarm
        await asyncio.sleep(PROCESS_SUPERVISION_INTERVAL_SECS)
    return None


def _start_webhook_server() -> subprocess.Popen[bytes]:
    return subprocess.Popen([
        sys.executable,
        "-m",
        "gunicorn",
        "--config",
        WEBHOOK_SERVER_GUNICORN_CONFIG,
        WEBHOOK_SERVER_APP,
    ])


async def _run() -> None:
    logger = Logger(get_current_span())
    processes: dict[ProcessKey, ProcessInfo] = {}

    multiprocessing.set_start_method("forkserver")

    def add_process(process: ProcessInfo) -> None:
        processes[process.key] = process
        logger.log_debug(f"started process {process.key.label}")

    async def _start_queue_runner() -> bool:
        runner_process = multiprocessing.Process(target=start_queue_runner)
        runner_process.start()
        queue_runner = ProcessInfo(
            key=CoreProcessKey(name=ProcessName.QUEUE_RUNNER),
            process=runner_process,
        )
        add_process(queue_runner)

        try:
            await _wait_queue_runner_online(
                queue_runner=queue_runner,
                is_shutdown_requested=_is_shutdown_requested,
            )
        except RuntimeError as e:
            logger.log_exception(e)
            await handle_shutdown(logger, processes=processes)
            return False
        return True

    def _start_service(service_to_start: ServiceToStart) -> None:
        service_process = multiprocessing.Process(
            target=run_service,
            kwargs={
                "service": service_to_start.service,
                "profile_metadata": service_to_start.profile_metadata,
            },
        )
        service_process.start()
        add_process(
            ProcessInfo(
                key=ServiceProcessKey(service_id=service_to_start.service.id),
                process=service_process,
            )
        )

    shutdown_requested = False

    def _shutdown_signal_handler(signum: int, frame: object) -> None:
        nonlocal shutdown_requested
        shutdown_requested = True

    def _is_shutdown_requested() -> bool:
        return shutdown_requested

    signal.signal(signal.SIGTERM, _shutdown_signal_handler)
    signal.signal(signal.SIGINT, _shutdown_signal_handler)

    webhook_server_process = await asyncio.to_thread(_start_webhook_server)
    add_process(
        ProcessInfo(
            key=CoreProcessKey(name=ProcessName.WEBHOOK_SERVER),
            process=webhook_server_process,
        )
    )

    async def _run_owned_processes() -> None:
        if _is_shutdown_requested():
            return
        if not await _start_queue_runner():
            sys.exit(1)
        if _is_shutdown_requested():
            return

        cron_process = multiprocessing.Process(target=cron_target)
        cron_process.start()
        add_process(
            ProcessInfo(
                key=CoreProcessKey(name=ProcessName.CRON_SERVER), process=cron_process
            )
        )

        services_by_id: dict[str, ServiceToStart] = {
            service_to_start.service.id: service_to_start
            for service_to_start in select_enabled_services(load_profiles())
        }
        for service_to_start in services_by_id.values():
            if _is_shutdown_requested():
                return
            _start_service(service_to_start)

        def _start_liveness_monitor() -> asyncio.Task[ProcessAlarm | None]:
            return asyncio.create_task(
                _monitor_queue_runner_liveness(
                    logger=logger,
                    queue_runner=processes[
                        CoreProcessKey(name=ProcessName.QUEUE_RUNNER)
                    ],
                    is_shutdown_requested=_is_shutdown_requested,
                )
            )

        liveness_monitor_task = _start_liveness_monitor()

        async def _stop_liveness_monitor() -> None:
            liveness_monitor_task.cancel()
            await asyncio.gather(liveness_monitor_task, return_exceptions=True)

        try:
            while not _is_shutdown_requested():
                liveness_alarm = (
                    liveness_monitor_task.result()
                    if liveness_monitor_task.done()
                    else None
                )
                process_alarm = check_process_alarms(logger, processes=processes)
                if process_alarm is None:
                    process_alarm = liveness_alarm
                match process_alarm:
                    case ProcessAlarmRestart():
                        match process_alarm.process.key:
                            case CoreProcessKey() as core_key:
                                match core_key.name:
                                    case ProcessName.QUEUE_RUNNER:
                                        await _stop_liveness_monitor()
                                        del processes[core_key]
                                        if not await _start_queue_runner():
                                            sys.exit(1)
                                        liveness_monitor_task = (
                                            _start_liveness_monitor()
                                        )
                                    case (
                                        ProcessName.CRON_SERVER
                                        | ProcessName.WEBHOOK_SERVER
                                    ):
                                        raise NotImplementedError(
                                            f"restarting {core_key.label} not yet implemented"
                                        )
                                    case _:
                                        assert_never(core_key.name)
                            case ServiceProcessKey() as service_key:
                                del processes[service_key]
                                _start_service(services_by_id[service_key.service_id])
                            case _:
                                assert_never(process_alarm.process.key)
                    case ProcessAlarmShutdownAll():
                        await handle_shutdown(logger, processes)
                        sys.exit(1)
                    case None:
                        pass
                    case _:
                        assert_never(process_alarm)
                await asyncio.sleep(PROCESS_SUPERVISION_INTERVAL_SECS)
        finally:
            await _stop_liveness_monitor()

    with hold_integration_ownership(
        engine=create_db_engine(IntegrationDBService.RUNNER),
        is_shutdown_requested=_is_shutdown_requested,
    ) as ownership:
        match ownership.outcome:
            case OwnershipOutcome.ACQUIRED:
                await _run_owned_processes()
            case OwnershipOutcome.SHUTDOWN_REQUESTED:
                pass
            case _:
                assert_never(ownership.outcome)
        await _shut_down_owned_processes(
            logger=logger, processes=processes, ownership=ownership
        )


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()

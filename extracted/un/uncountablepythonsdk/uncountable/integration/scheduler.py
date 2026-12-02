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

from uncountable.core.environment import get_local_admin_server_port
from uncountable.integration.db.connect import IntegrationDBService, create_db_engine
from uncountable.integration.entrypoint import main as cron_target
from uncountable.integration.ownership_lock import (
    OwnershipOutcome,
    hold_integration_ownership,
)
from uncountable.integration.queue_runner.command_server import (
    is_command_server_responsive,
)
from uncountable.integration.queue_runner.queue_runner import start_queue_runner
from uncountable.integration.queue_runner.types import RESTART_EXIT_CODE
from uncountable.integration.scan_profiles import load_profiles
from uncountable.integration.service_runner import (
    ServiceToStart,
    run_service,
    select_enabled_services,
)
from uncountable.integration.telemetry import Logger

SHUTDOWN_TIMEOUT_SECS = 30
MAX_QUEUE_RUNNER_HEALTH_CHECKS = 10
QUEUE_RUNNER_HEALTH_CHECK_DELAY_SECS = 1
QUEUE_RUNNER_STARTUP_TIMEOUT_SECS = 60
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


def _wait_for_process(
    logger: Logger, proc_info: ProcessInfo, timeout_secs: int
) -> bool:
    start = time.time()
    while time.time() - start < timeout_secs:
        if not proc_info.is_alive:
            logger.log_debug(f"{proc_info.key.label} shut down successfully")
            return True
        time.sleep(1)
    return False


def handle_shutdown(logger: Logger, processes: dict[ProcessKey, ProcessInfo]) -> None:
    logger.log_debug("received shutdown command, shutting down sub-processes")

    cron_key = CoreProcessKey(name=ProcessName.CRON_SERVER)
    cron = processes.get(cron_key)
    if cron is not None and cron.is_alive:
        logger.log_debug("stopping cron_server first to prevent new job submissions")
        cron.process.terminate()
        if not _wait_for_process(logger, cron, timeout_secs=10):
            logger.log_warning("cron_server did not stop in time, killing")
            cron.process.kill()

    remaining = [p for key, p in processes.items() if key != cron_key]
    for proc_info in remaining:
        if proc_info.is_alive:
            proc_info.process.terminate()

    shutdown_start = time.time()
    still_living = [p for p in remaining if p.is_alive]
    while (
        time.time() - shutdown_start < SHUTDOWN_TIMEOUT_SECS and len(still_living) > 0
    ):
        logger.log_debug(
            "waiting for sub-processes to shut down",
            attributes={"still_living_processes": [p.key.label for p in still_living]},
        )
        still_living = [p for p in still_living if p.is_alive]
        time.sleep(1)

    for proc_info in still_living:
        logger.log_warning(
            f"{proc_info.key.label} failed to shut down after {SHUTDOWN_TIMEOUT_SECS} seconds, forcefully terminating"
        )
        proc_info.process.kill()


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


def _is_queue_runner_responsive() -> bool:
    num_attempts = 0
    while num_attempts < MAX_QUEUE_RUNNER_HEALTH_CHECKS:
        if is_command_server_responsive(port=get_local_admin_server_port()):
            return True
        num_attempts += 1
        time.sleep(QUEUE_RUNNER_HEALTH_CHECK_DELAY_SECS)
    return False


@dataclass(kw_only=True)
class QueueRunnerLivenessMonitor:
    last_check_at: float = field(default_factory=time.monotonic)
    failed_checks: int = 0

    def get_alarm(
        self, *, logger: Logger, queue_runner: ProcessInfo
    ) -> ProcessAlarm | None:
        if (
            time.monotonic() - self.last_check_at
            < QUEUE_RUNNER_LIVENESS_CHECK_INTERVAL_SECS
        ):
            return None
        if _is_queue_runner_responsive() or not queue_runner.is_alive:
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


def _wait_queue_runner_online(
    *, queue_runner: ProcessInfo, is_shutdown_requested: Callable[[], bool]
) -> None:
    started_at = time.monotonic()
    while time.monotonic() - started_at < QUEUE_RUNNER_STARTUP_TIMEOUT_SECS:
        if is_shutdown_requested():
            return
        if not queue_runner.is_alive:
            raise Exception(
                "queue runner exited before coming online; "
                f"exit code is {queue_runner.exitcode}"
            )
        if is_command_server_responsive(port=get_local_admin_server_port()):
            return
        time.sleep(QUEUE_RUNNER_HEALTH_CHECK_DELAY_SECS)
    raise Exception(
        "queue runner failed to come online after "
        f"{QUEUE_RUNNER_STARTUP_TIMEOUT_SECS} seconds"
    )


def main() -> None:
    logger = Logger(get_current_span())
    processes: dict[ProcessKey, ProcessInfo] = {}

    multiprocessing.set_start_method("forkserver")

    def add_process(process: ProcessInfo) -> None:
        processes[process.key] = process
        logger.log_debug(f"started process {process.key.label}")

    def _start_queue_runner() -> None:
        runner_process = multiprocessing.Process(target=start_queue_runner)
        runner_process.start()
        queue_runner = ProcessInfo(
            key=CoreProcessKey(name=ProcessName.QUEUE_RUNNER),
            process=runner_process,
        )
        add_process(queue_runner)

        try:
            _wait_queue_runner_online(
                queue_runner=queue_runner,
                is_shutdown_requested=_is_shutdown_requested,
            )
        except Exception as e:
            logger.log_exception(e)
            handle_shutdown(logger, processes=processes)
            return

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

    def _sigterm_handler(signum: int, frame: object) -> None:
        nonlocal shutdown_requested
        shutdown_requested = True

    def _is_shutdown_requested() -> bool:
        return shutdown_requested

    signal.signal(signal.SIGTERM, _sigterm_handler)

    webhook_server_process = subprocess.Popen([
        sys.executable,
        "-m",
        "gunicorn",
        "--config",
        WEBHOOK_SERVER_GUNICORN_CONFIG,
        WEBHOOK_SERVER_APP,
    ])
    add_process(
        ProcessInfo(
            key=CoreProcessKey(name=ProcessName.WEBHOOK_SERVER),
            process=webhook_server_process,
        )
    )

    def _run_owned_processes() -> None:
        if _is_shutdown_requested():
            return
        _start_queue_runner()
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

        queue_runner_liveness = QueueRunnerLivenessMonitor()
        try:
            while not _is_shutdown_requested():
                process_alarm = check_process_alarms(logger, processes=processes)
                if process_alarm is None:
                    process_alarm = queue_runner_liveness.get_alarm(
                        logger=logger,
                        queue_runner=processes[
                            CoreProcessKey(name=ProcessName.QUEUE_RUNNER)
                        ],
                    )
                match process_alarm:
                    case ProcessAlarmRestart():
                        match process_alarm.process.key:
                            case CoreProcessKey() as core_key:
                                match core_key.name:
                                    case ProcessName.QUEUE_RUNNER:
                                        del processes[
                                            CoreProcessKey(
                                                name=ProcessName.QUEUE_RUNNER
                                            )
                                        ]
                                        _start_queue_runner()
                                        queue_runner_liveness = (
                                            QueueRunnerLivenessMonitor()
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
                        handle_shutdown(logger, processes)
                        sys.exit(1)
                    case None:
                        pass
                    case _:
                        assert_never(process_alarm)
                time.sleep(1)
        except KeyboardInterrupt:
            pass

    with hold_integration_ownership(
        engine=create_db_engine(IntegrationDBService.RUNNER),
        is_shutdown_requested=_is_shutdown_requested,
    ) as ownership_outcome:
        match ownership_outcome:
            case OwnershipOutcome.ACQUIRED:
                _run_owned_processes()
            case OwnershipOutcome.SHUTDOWN_REQUESTED:
                pass
            case _:
                assert_never(ownership_outcome)
        handle_shutdown(logger, processes=processes)


if __name__ == "__main__":
    main()

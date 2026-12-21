import multiprocessing
import signal
from dataclasses import dataclass
from multiprocessing.connection import Connection
from multiprocessing.context import ForkServerContext
from multiprocessing.process import BaseProcess
from typing import Final

from uncountable.integration.queue_runner import job_runner
from uncountable.integration.queue_runner.job_runner import (
    build_job_logger,
    get_registered_job_details,
    run_queued_job,
)
from uncountable.integration.telemetry import get_otel_tracer
from uncountable.types import job_definition_t, queued_job_t

_SIGNAL_NAMES_BY_NUMBER: Final = {
    member.value: member.name for member in signal.Signals
}
_JOB_PROCESS_START_METHOD: Final = "forkserver"
_FORKSERVER_PROFILE_PRELOAD_MODULE: Final = (
    "uncountable.integration.queue_runner.forkserver_profile_preload"
)
_FORKSERVER_HEAP_FREEZE_MODULE: Final = (
    "uncountable.integration.queue_runner.forkserver_heap_freeze"
)


@dataclass(kw_only=True, frozen=True)
class JobProcess:
    process: BaseProcess
    result_connection: Connection


def preloaded_job_process_context() -> ForkServerContext:
    context = multiprocessing.get_context(_JOB_PROCESS_START_METHOD)
    context.set_forkserver_preload([
        job_runner.__name__,
        _FORKSERVER_PROFILE_PRELOAD_MODULE,
        _FORKSERVER_HEAP_FREEZE_MODULE,
    ])
    return context


def _noop_job_target() -> None:
    return None


def _run_job_in_child(
    queued_job: queued_job_t.QueuedJob, result_conn: Connection
) -> None:
    result = run_queued_job(queued_job)
    result_conn.send(result)
    result_conn.close()


def _describe_exit_code(exit_code: int) -> str:
    if exit_code < 0:
        signal_number = -exit_code
        signal_name = _SIGNAL_NAMES_BY_NUMBER.get(signal_number)
        if signal_name is None:
            return f"killed by signal {signal_number}"
        return f"killed by signal {signal_name} ({signal_number})"
    if exit_code == 0:
        return "exited without returning a result"
    return f"exited with non-zero status {exit_code}"


def _log_abnormal_exit(*, queued_job: queued_job_t.QueuedJob, exit_code: int) -> None:
    job_details = get_registered_job_details(queued_job.job_ref_name)
    with get_otel_tracer().start_as_current_span(
        name=f"supervised_job_crash: {queued_job.job_ref_name}"
    ) as span:
        job_logger = build_job_logger(
            span=span, queued_job=queued_job, job_details=job_details
        )
        job_logger.log_error(
            "job process terminated abnormally",
            attributes={
                "job.exit_code": exit_code,
                "job.exit_description": _describe_exit_code(exit_code),
            },
        )


def start_job_forkserver(*, context: ForkServerContext) -> None:
    process = context.Process(target=_noop_job_target)
    process.start()
    process.join()
    process.close()


def start_job_process(
    *, context: ForkServerContext, queued_job: queued_job_t.QueuedJob
) -> JobProcess:
    result_connection, send_connection = context.Pipe(duplex=False)
    process = context.Process(
        target=_run_job_in_child, args=(queued_job, send_connection)
    )
    process.start()
    send_connection.close()
    return JobProcess(process=process, result_connection=result_connection)


def collect_exited_job_result(
    *, queued_job: queued_job_t.QueuedJob, job_process: JobProcess
) -> job_definition_t.JobResult:
    job_process.process.join()
    exit_code = job_process.process.exitcode
    assert exit_code is not None

    if exit_code == 0 and job_process.result_connection.poll():
        result = job_process.result_connection.recv()
        assert isinstance(result, job_definition_t.JobResult)
    else:
        _log_abnormal_exit(queued_job=queued_job, exit_code=exit_code)
        result = job_definition_t.JobResult(success=False)

    _close_job_process_resources(job_process=job_process)
    return result


def _close_job_process_resources(*, job_process: JobProcess) -> None:
    job_process.result_connection.close()
    job_process.process.close()


def collect_cancelled_job_result(
    *, job_process: JobProcess
) -> job_definition_t.JobResult:
    job_process.process.join()
    _close_job_process_resources(job_process=job_process)
    return job_definition_t.JobResult(success=False)

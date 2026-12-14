import asyncio
import multiprocessing.connection
import typing
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from multiprocessing.context import ForkServerContext

from opentelemetry.trace import get_current_span

from uncountable.integration.queue_runner import run_blocking_operation
from uncountable.integration.queue_runner.datastore import Datastore
from uncountable.integration.queue_runner.job_locks import JobLocks
from uncountable.integration.queue_runner.job_process import (
    collect_cancelled_job_result,
    collect_exited_job_result,
    start_job_process,
)
from uncountable.integration.queue_runner.running_job import (
    RunningJob,
    RunningJobState,
)
from uncountable.integration.queue_runner.types import ListenQueue, ResultQueue
from uncountable.integration.telemetry import Logger
from uncountable.types import job_definition_t, queued_job_t

REPEATED_START_ERROR_MIN_PREVIOUS_ATTEMPTS = 2
JOB_LOCK_POLL_INTERVAL_SECS = 1


def _collect_running_job_result(
    *, queued_job: queued_job_t.QueuedJob, running_job: RunningJob
) -> job_definition_t.JobResult:
    match running_job.state:
        case RunningJobState.RUNNING:
            running_job.state = RunningJobState.EXITED
            return collect_exited_job_result(
                queued_job=queued_job, job_process=running_job.job_process
            )
        case RunningJobState.CANCELLED:
            return collect_cancelled_job_result(job_process=running_job.job_process)
        case RunningJobState.EXITED:
            raise AssertionError(
                f"job {queued_job.queued_job_uuid} was marked exited before its exit wait finished"
            )
        case _:
            typing.assert_never(running_job.state)


class Worker:
    def __init__(
        self,
        *,
        process_context: ForkServerContext,
        process_slots: asyncio.Semaphore,
        process_exit_waiter: ThreadPoolExecutor,
        listen_queue: ListenQueue,
        result_queue: ResultQueue,
        datastore: Datastore,
        running_jobs: dict[str, RunningJob],
        job_state_lock: asyncio.Lock,
        shutdown_event: asyncio.Event,
        job_locks: JobLocks,
    ) -> None:
        self.process_context = process_context
        self.process_slots = process_slots
        self.process_exit_waiter = process_exit_waiter
        self.listen_queue = listen_queue
        self.result_queue = result_queue
        self.datastore = datastore
        self.running_jobs = running_jobs
        self.job_state_lock = job_state_lock
        self.shutdown_event = shutdown_event
        self.job_locks = job_locks

    async def _wait_for_job_lock(self, *, queued_job_uuid: str) -> bool:
        while not self.shutdown_event.is_set():
            if await run_blocking_operation(
                operation=partial(
                    self.job_locks.try_acquire, queued_job_uuid=queued_job_uuid
                )
            ):
                return True
            await asyncio.sleep(JOB_LOCK_POLL_INTERVAL_SECS)
        return False

    async def run_worker_loop(self) -> None:
        logger = Logger(get_current_span())
        while True:
            try:
                queued_job = await self.listen_queue.get()
                if not await self._wait_for_job_lock(
                    queued_job_uuid=queued_job.queued_job_uuid
                ):
                    continue
                async with self.process_slots:
                    async with self.job_state_lock:
                        stored_job = await run_blocking_operation(
                            operation=partial(
                                self.datastore.get_queued_job,
                                uuid=queued_job.queued_job_uuid,
                            )
                        )
                        if (
                            stored_job is None
                            or stored_job.status != queued_job_t.JobStatus.QUEUED
                            or self.shutdown_event.is_set()
                        ):
                            await run_blocking_operation(
                                operation=partial(
                                    self.job_locks.release,
                                    queued_job_uuid=queued_job.queued_job_uuid,
                                )
                            )
                            continue
                        if (
                            queued_job.num_attempts
                            >= REPEATED_START_ERROR_MIN_PREVIOUS_ATTEMPTS
                        ):
                            logger.log_error(
                                "Starting queued job again after earlier attempts.",
                                attributes={
                                    "job.id": queued_job.job_ref_name,
                                    "job.queued_job_uuid": queued_job.queued_job_uuid,
                                    "job.num_previous_attempts": queued_job.num_attempts,
                                },
                            )
                        running_job = RunningJob(
                            job_process=start_job_process(
                                context=self.process_context, queued_job=queued_job
                            ),
                            state=RunningJobState.RUNNING,
                        )
                        self.running_jobs[queued_job.queued_job_uuid] = running_job
                    increment_attempt_task = asyncio.create_task(
                        run_blocking_operation(
                            operation=partial(
                                self.datastore.increment_num_attempts,
                                queued_job.queued_job_uuid,
                            )
                        )
                    )
                    try:
                        await asyncio.shield(increment_attempt_task)
                    finally:
                        await increment_attempt_task
                    await asyncio.get_running_loop().run_in_executor(
                        self.process_exit_waiter,
                        multiprocessing.connection.wait,
                        [running_job.job_process.process.sentinel],
                    )
                    result = _collect_running_job_result(
                        queued_job=queued_job, running_job=running_job
                    )
                await self.result_queue.put(
                    queued_job_t.QueuedJobResult(
                        job_result=result, queued_job_uuid=queued_job.queued_job_uuid
                    )
                )
            except BaseException as e:
                logger.log_exception(e)
                raise

import asyncio
import sys
import typing
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import partial
from multiprocessing.context import ForkServerContext
from typing import Protocol

from opentelemetry.trace import get_current_span

from uncountable.core.environment import (
    get_dedicated_job_subqueues,
    get_max_job_attempts,
    get_max_job_workers,
)
from uncountable.integration.queue_runner import run_blocking_operation
from uncountable.integration.queue_runner.command_handlers import (
    handle_cancel_job_command,
    handle_enqueue_job_command,
    handle_retry_job_command,
    handle_vacuum_queued_jobs_command,
)
from uncountable.integration.queue_runner.command_server import (
    CommandEnqueueJob,
    CommandQueue,
    CommandRetryJob,
    CommandTask,
)
from uncountable.integration.queue_runner.command_server.types import (
    CommandCancelJob,
    CommandVaccuumQueuedJobs,
)
from uncountable.integration.queue_runner.datastore import Datastore
from uncountable.integration.queue_runner.job_dispatcher import JobDispatcher
from uncountable.integration.queue_runner.job_locks import JobLocks
from uncountable.integration.queue_runner.job_process import (
    preloaded_job_process_context,
    start_job_forkserver,
)
from uncountable.integration.queue_runner.running_job import (
    RunningJob,
    RunningJobState,
)
from uncountable.integration.queue_runner.types import (
    ExcludedJobRefNameSelection,
    IncludedJobRefNameSelection,
    JobRefNameSelection,
    is_job_ref_name_selected,
)
from uncountable.integration.queue_runner.worker import Worker
from uncountable.integration.scan_profiles import load_profiles
from uncountable.integration.telemetry import Logger
from uncountable.types import job_definition_t, queued_job_t

from .types import ResultQueue, ResultTask, get_job_process_shutdown_timeout_secs

QUEUED_JOB_POLL_INTERVAL_SECS = 1
_PROCESS_EXIT_WAITER_THREAD_NAME_PREFIX: typing.Final = "job_process_exit_waiter"


@dataclass(kw_only=True, frozen=True)
class JobListenerKey:
    profile_name: str
    subqueue_name: str = "default"


class JobScheduler(Protocol):
    async def __call__(
        self,
        *,
        command_queue: CommandQueue,
        datastore: Datastore,
        shutdown_event: asyncio.Event,
        scheduler_stopped: asyncio.Event,
        job_locks: JobLocks,
        scheduler_ready: asyncio.Event,
    ) -> None: ...


def _get_job_worker_key(
    *, job_definition: job_definition_t.JobDefinition, profile_name: str
) -> JobListenerKey:
    if job_definition.subqueue_name is not None:
        return JobListenerKey(
            profile_name=profile_name, subqueue_name=job_definition.subqueue_name
        )
    return JobListenerKey(profile_name=profile_name)


def _list_dedicated_job_ref_names() -> frozenset[str]:
    dedicated_job_subqueues = get_dedicated_job_subqueues()
    return frozenset(
        job_definition.id
        for profile in load_profiles()
        for job_definition in profile.jobs
        if _get_job_worker_key(
            job_definition=job_definition, profile_name=profile.name
        ).subqueue_name
        in dedicated_job_subqueues
    )


def on_worker_crash(
    *,
    worker_key: JobListenerKey,
) -> typing.Callable[[asyncio.Task[None]], None]:
    def hook(task: asyncio.Task) -> None:
        if task.cancelled():
            return
        Logger(get_current_span()).log_exception(
            Exception(
                f"worker {worker_key.profile_name}_{worker_key.subqueue_name} crashed unexpectedly"
            )
        )
        sys.exit(1)

    return hook


def _start_workers(
    *,
    process_context: ForkServerContext,
    process_slots: asyncio.Semaphore,
    process_exit_waiter: ThreadPoolExecutor,
    result_queue: ResultQueue,
    datastore: Datastore,
    worker_tasks: list[asyncio.Task[None]],
    running_jobs: dict[str, RunningJob],
    job_state_lock: asyncio.Lock,
    shutdown_event: asyncio.Event,
    job_ref_name_selection: JobRefNameSelection,
    job_locks: JobLocks,
) -> dict[str, Worker]:
    profiles = load_profiles()
    job_queue_worker_lookup: dict[JobListenerKey, Worker] = {}
    job_worker_lookup: dict[str, Worker] = {}
    for profile in profiles:
        for job_definition in profile.jobs:
            if not is_job_ref_name_selected(
                job_ref_name_selection=job_ref_name_selection,
                job_ref_name=job_definition.id,
            ):
                continue
            job_worker_key = _get_job_worker_key(
                job_definition=job_definition, profile_name=profile.name
            )
            if job_worker_key not in job_queue_worker_lookup:
                worker = Worker(
                    process_context=process_context,
                    process_slots=process_slots,
                    process_exit_waiter=process_exit_waiter,
                    listen_queue=asyncio.Queue(),
                    result_queue=result_queue,
                    datastore=datastore,
                    running_jobs=running_jobs,
                    job_state_lock=job_state_lock,
                    shutdown_event=shutdown_event,
                    job_locks=job_locks,
                )
                task = asyncio.create_task(worker.run_worker_loop())
                task.add_done_callback(on_worker_crash(worker_key=job_worker_key))
                worker_tasks.append(task)
                job_queue_worker_lookup[job_worker_key] = worker
            job_worker_lookup[job_definition.id] = job_queue_worker_lookup[
                job_worker_key
            ]
    return job_worker_lookup


def _kill_running_job_processes(*, running_jobs: dict[str, RunningJob]) -> None:
    for running_job in running_jobs.values():
        if running_job.state == RunningJobState.RUNNING:
            running_job.job_process.process.kill()


async def _record_job_result(
    *,
    queued_job_result: queued_job_t.QueuedJobResult,
    datastore: Datastore,
    job_dispatcher: JobDispatcher,
    running_jobs: dict[str, RunningJob],
    job_locks: JobLocks,
) -> None:
    job_status = (
        queued_job_t.JobStatus.SUCCESS
        if queued_job_result.job_result.success
        else queued_job_t.JobStatus.FAILED
    )
    await run_blocking_operation(
        operation=partial(
            datastore.update_job_status,
            queued_job_result.queued_job_uuid,
            job_status,
        )
    )
    await run_blocking_operation(
        operation=partial(
            job_locks.release, queued_job_uuid=queued_job_result.queued_job_uuid
        )
    )
    job_dispatcher.dispatched_job_uuids.discard(queued_job_result.queued_job_uuid)
    del running_jobs[queued_job_result.queued_job_uuid]


async def _record_results_until_shutdown_deadline(
    *,
    result_task: ResultTask,
    result_queue: ResultQueue,
    datastore: Datastore,
    job_dispatcher: JobDispatcher,
    running_jobs: dict[str, RunningJob],
    job_locks: JobLocks,
) -> None:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + get_job_process_shutdown_timeout_secs()
    while running_jobs:
        finished, _ = await asyncio.wait(
            [result_task], timeout=max(0.0, deadline - loop.time())
        )
        if not finished:
            break
        await _record_job_result(
            queued_job_result=result_task.result(),
            datastore=datastore,
            job_dispatcher=job_dispatcher,
            running_jobs=running_jobs,
            job_locks=job_locks,
        )
        result_task = asyncio.create_task(result_queue.get())
    result_task.cancel()


async def _stop_scheduler(
    *,
    worker_tasks: list[asyncio.Task[None]],
    result_task: ResultTask,
    result_queue: ResultQueue,
    datastore: Datastore,
    job_dispatcher: JobDispatcher,
    running_jobs: dict[str, RunningJob],
    job_locks: JobLocks,
) -> None:
    await _record_results_until_shutdown_deadline(
        result_task=result_task,
        result_queue=result_queue,
        datastore=datastore,
        job_dispatcher=job_dispatcher,
        running_jobs=running_jobs,
        job_locks=job_locks,
    )
    for worker_task in worker_tasks:
        worker_task.cancel()
    _kill_running_job_processes(running_jobs=running_jobs)
    await run_blocking_operation(
        operation=partial(
            datastore.decrement_num_attempts,
            queued_job_uuids=list(running_jobs),
        )
    )
    for queued_job_uuid in running_jobs:
        await run_blocking_operation(
            operation=partial(job_locks.release, queued_job_uuid=queued_job_uuid)
        )


async def start_scheduler(
    *,
    command_queue: CommandQueue,
    datastore: Datastore,
    shutdown_event: asyncio.Event,
    scheduler_stopped: asyncio.Event,
    job_locks: JobLocks,
    scheduler_ready: asyncio.Event,
) -> None:
    await _start_scheduler(
        command_queue=command_queue,
        datastore=datastore,
        shutdown_event=shutdown_event,
        scheduler_stopped=scheduler_stopped,
        job_ref_name_selection=ExcludedJobRefNameSelection(
            job_ref_names=_list_dedicated_job_ref_names(),
        ),
        job_locks=job_locks,
        scheduler_ready=scheduler_ready,
    )


async def start_dedicated_scheduler(
    *,
    command_queue: CommandQueue,
    datastore: Datastore,
    shutdown_event: asyncio.Event,
    scheduler_stopped: asyncio.Event,
    job_locks: JobLocks,
    scheduler_ready: asyncio.Event,
) -> None:
    await _start_scheduler(
        command_queue=command_queue,
        datastore=datastore,
        shutdown_event=shutdown_event,
        scheduler_stopped=scheduler_stopped,
        job_ref_name_selection=IncludedJobRefNameSelection(
            job_ref_names=_list_dedicated_job_ref_names(),
        ),
        job_locks=job_locks,
        scheduler_ready=scheduler_ready,
    )


async def _start_scheduler(
    *,
    command_queue: CommandQueue,
    datastore: Datastore,
    shutdown_event: asyncio.Event,
    scheduler_stopped: asyncio.Event,
    job_ref_name_selection: JobRefNameSelection,
    job_locks: JobLocks,
    scheduler_ready: asyncio.Event,
) -> None:
    logger = Logger(get_current_span())
    result_queue: ResultQueue = asyncio.Queue()

    worker_tasks: list[asyncio.Task[None]] = []
    running_jobs: dict[str, RunningJob] = {}

    max_job_workers = get_max_job_workers()
    process_exit_waiter = ThreadPoolExecutor(
        max_workers=max_job_workers,
        thread_name_prefix=_PROCESS_EXIT_WAITER_THREAD_NAME_PREFIX,
    )
    try:
        job_state_lock = asyncio.Lock()
        process_context = preloaded_job_process_context()
        await run_blocking_operation(
            operation=partial(start_job_forkserver, context=process_context)
        )
        job_worker_lookup = _start_workers(
            process_context=process_context,
            process_slots=asyncio.Semaphore(max_job_workers),
            process_exit_waiter=process_exit_waiter,
            result_queue=result_queue,
            datastore=datastore,
            worker_tasks=worker_tasks,
            running_jobs=running_jobs,
            job_state_lock=job_state_lock,
            shutdown_event=shutdown_event,
            job_ref_name_selection=job_ref_name_selection,
            job_locks=job_locks,
        )

        job_dispatcher = JobDispatcher(
            datastore=datastore,
            job_worker_lookup=job_worker_lookup,
            job_ref_name_selection=job_ref_name_selection,
            logger=logger,
            max_attempts=get_max_job_attempts(),
        )

        await job_dispatcher.dispatch_undispatched_queued_jobs()

        result_task: ResultTask = asyncio.create_task(result_queue.get())
        command_task: CommandTask = asyncio.create_task(command_queue.get())
        poll_task = asyncio.create_task(asyncio.sleep(QUEUED_JOB_POLL_INTERVAL_SECS))
        shutdown_task = asyncio.create_task(shutdown_event.wait())
        scheduler_ready.set()

        while True:
            finished, _ = await asyncio.wait(
                [result_task, command_task, poll_task, shutdown_task],
                return_when=asyncio.FIRST_COMPLETED,
            )

            for task in finished:
                if task == shutdown_task:
                    logger.log_debug("shutdown signal received, stopping scheduler")
                    command_task.cancel()
                    poll_task.cancel()
                    scheduler_stopped.set()
                    await _stop_scheduler(
                        worker_tasks=worker_tasks,
                        result_task=result_task,
                        result_queue=result_queue,
                        datastore=datastore,
                        job_dispatcher=job_dispatcher,
                        running_jobs=running_jobs,
                        job_locks=job_locks,
                    )
                    return
                if task == command_task:
                    command = command_task.result()
                    match command:
                        case CommandEnqueueJob():
                            await handle_enqueue_job_command(
                                command=command, job_dispatcher=job_dispatcher
                            )
                        case CommandRetryJob():
                            await handle_retry_job_command(
                                command=command, job_dispatcher=job_dispatcher
                            )
                        case CommandVaccuumQueuedJobs():
                            await handle_vacuum_queued_jobs_command(
                                datastore=datastore, logger=logger
                            )
                        case CommandCancelJob():
                            await handle_cancel_job_command(
                                command=command,
                                job_dispatcher=job_dispatcher,
                                running_jobs=running_jobs,
                                job_state_lock=job_state_lock,
                            )
                        case _:
                            typing.assert_never(command)
                    command_task = asyncio.create_task(command_queue.get())
                elif task == result_task:
                    await _record_job_result(
                        queued_job_result=result_task.result(),
                        datastore=datastore,
                        job_dispatcher=job_dispatcher,
                        running_jobs=running_jobs,
                        job_locks=job_locks,
                    )
                    result_task = asyncio.create_task(result_queue.get())
                elif task == poll_task:
                    await job_dispatcher.dispatch_undispatched_queued_jobs()
                    poll_task = asyncio.create_task(
                        asyncio.sleep(QUEUED_JOB_POLL_INTERVAL_SECS)
                    )
    finally:
        for worker_task in worker_tasks:
            worker_task.cancel()
        _kill_running_job_processes(running_jobs=running_jobs)
        await run_blocking_operation(
            operation=partial(
                process_exit_waiter.shutdown, wait=True, cancel_futures=True
            )
        )

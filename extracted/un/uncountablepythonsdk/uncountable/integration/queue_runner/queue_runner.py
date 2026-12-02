import asyncio
import signal

from uncountable.integration.db.connect import IntegrationDBService, create_db_engine
from uncountable.integration.queue_runner.command_server import serve
from uncountable.integration.queue_runner.command_server.types import CommandQueue
from uncountable.integration.queue_runner.datastore import create_datastore
from uncountable.integration.queue_runner.job_scheduler import (
    JobScheduler,
    start_dedicated_scheduler,
    start_scheduler,
)


async def _queue_runner_loop(*, scheduler: JobScheduler) -> None:
    command_queue: CommandQueue = asyncio.Queue()
    engine = create_db_engine(IntegrationDBService.RUNNER)
    datastore = create_datastore(engine)

    scheduler_stopped = asyncio.Event()
    command_server = asyncio.create_task(
        serve(
            command_queue=command_queue,
            datastore=datastore,
            scheduler_stopped=scheduler_stopped,
        )
    )

    shutdown_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    loop.add_signal_handler(signal.SIGTERM, shutdown_event.set)

    scheduler_task = asyncio.create_task(
        scheduler(
            command_queue=command_queue,
            datastore=datastore,
            shutdown_event=shutdown_event,
        )
    )

    try:
        await scheduler_task
    finally:
        scheduler_stopped.set()
    await command_server


def _start_queue_runner(*, scheduler: JobScheduler) -> None:
    loop = asyncio.new_event_loop()
    loop.run_until_complete(_queue_runner_loop(scheduler=scheduler))
    loop.close()


def start_queue_runner() -> None:
    _start_queue_runner(scheduler=start_scheduler)


def start_dedicated_queue_runner() -> None:
    _start_queue_runner(scheduler=start_dedicated_scheduler)


if __name__ == "__main__":
    start_queue_runner()

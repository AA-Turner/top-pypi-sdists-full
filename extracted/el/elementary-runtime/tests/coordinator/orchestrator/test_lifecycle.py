import asyncio

import pytest

from elementary_runtime.coordinator.orchestrator.lifecycle import (
    BackgroundJobs,
    Deadline,
    StopSignal,
)


async def test_sleep_returns_false_when_the_timeout_elapses() -> None:
    stop = StopSignal()
    assert await stop.sleep(0.01) is False
    assert stop.is_set is False


async def test_sleep_returns_immediately_when_already_stopped() -> None:
    stop = StopSignal()
    stop.request_stop()
    assert await stop.sleep(30) is True


async def test_fail_keeps_the_first_error() -> None:
    stop = StopSignal()
    stop.fail(RuntimeError("first"))
    stop.fail(RuntimeError("second"))
    assert stop.is_set
    assert isinstance(stop.error, RuntimeError)
    assert str(stop.error) == "first"
    with pytest.raises(RuntimeError, match="first"):
        stop.raise_if_failed()


def test_deadline_remaining_is_never_negative() -> None:
    deadline = Deadline(0)
    assert deadline.get_remaining() == 0


async def test_failed_job_stops_and_records_the_error() -> None:
    stop = StopSignal()
    jobs = BackgroundJobs(stop)

    async def fail() -> None:
        raise RuntimeError("boom")

    jobs.spawn(fail())
    await stop.wait()
    with pytest.raises(RuntimeError, match="boom"):
        stop.raise_if_failed()


async def test_cancel_all_cancels_pending_jobs_without_failing() -> None:
    stop = StopSignal()
    jobs = BackgroundJobs(stop)
    started = asyncio.Event()

    async def block() -> None:
        started.set()
        await asyncio.Event().wait()

    jobs.spawn(block())
    await started.wait()
    assert len(jobs) == 1
    await jobs.cancel_all()
    assert len(jobs) == 0
    assert stop.error is None


async def test_wait_all_reports_timeout() -> None:
    stop = StopSignal()
    jobs = BackgroundJobs(stop)

    async def block() -> None:
        await asyncio.Event().wait()

    jobs.spawn(block())
    assert await jobs.wait_all(0.01) is False
    await jobs.cancel_all()

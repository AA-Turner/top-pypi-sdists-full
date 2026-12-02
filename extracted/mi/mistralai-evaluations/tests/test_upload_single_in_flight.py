import asyncio
from collections.abc import Awaitable, Callable, Iterable
from typing import Any
from unittest.mock import MagicMock

import pytest

from mistralai.evaluations._upload import _StreamingUploader
from mistralai.evaluations.models import EvaluationRunRecord


class _FakeUpload:
    def __init__(self, delay: float = 0.05, fail_first: int = 0) -> None:
        self.delay = delay
        self.fail_first = fail_first
        self.in_flight = 0
        self.max_in_flight = 0
        self.batch_sizes: list[int] = []
        self.calls = 0

    async def __call__(self, run_id: str, payload: Any) -> None:
        self.calls += 1
        self.in_flight += 1
        self.max_in_flight = max(self.max_in_flight, self.in_flight)
        try:
            await asyncio.sleep(self.delay)
            if self.calls <= self.fail_first:
                msg = "boom"
                raise RuntimeError(msg)
            self.batch_sizes.append(len(payload.records))
        finally:
            self.in_flight -= 1


def _uploader(upload: Any, n: int, batch_size: int = 5) -> _StreamingUploader:
    return _StreamingUploader(
        endpoints=MagicMock(),
        run_id="run",
        record_ids=[f"id-{i}" for i in range(n)],
        evaluator_name_to_id={},
        batch_size=batch_size,
        upload_records=upload,
    )


def _record() -> EvaluationRunRecord:
    return EvaluationRunRecord(input_record={})


async def test_single_upload_in_flight_with_many_workers() -> None:
    upload = _FakeUpload()
    n = 100
    uploader = _uploader(upload, n)
    callback = uploader.callback()
    sem = asyncio.Semaphore(10)

    async def worker(i: int) -> None:
        async with sem:
            await asyncio.sleep(0.001)
            await callback(i, _record())

    await asyncio.gather(*(worker(i) for i in range(n)))
    await uploader.flush_remaining()

    assert upload.max_in_flight == 1
    assert uploader.uploaded_record_count == n


async def test_workers_not_blocked_while_upload_in_flight() -> None:
    upload = _FakeUpload(delay=0.3)
    uploader = _uploader(upload, 20)
    callback = uploader.callback()

    uploading = asyncio.create_task(_feed(callback, range(5)))
    await asyncio.sleep(0.05)
    assert upload.in_flight == 1

    # Records completing during the upload return immediately.
    await asyncio.wait_for(_feed(callback, range(5, 15)), timeout=0.1)
    assert upload.in_flight == 1
    assert upload.calls == 1

    await uploading
    await uploader.flush_remaining()
    assert upload.max_in_flight == 1
    assert uploader.uploaded_record_count == 15


async def _feed(callback: Callable[[int, EvaluationRunRecord], Awaitable[None]], indices: Iterable[int]) -> None:
    for i in indices:
        await callback(i, _record())


async def test_flush_remaining_waits_for_in_flight_upload_then_drains() -> None:
    upload = _FakeUpload(delay=0.2)
    uploader = _uploader(upload, 20)
    callback = uploader.callback()

    uploading = asyncio.create_task(_feed(callback, range(5)))
    await asyncio.sleep(0.05)
    await _feed(callback, range(5, 8))

    flushing = asyncio.create_task(uploader.flush_remaining())
    await asyncio.sleep(0.05)
    assert upload.calls == 1
    assert not flushing.done()

    await asyncio.gather(uploading, flushing)
    assert upload.max_in_flight == 1
    assert upload.batch_sizes == [5, 3]
    assert uploader.uploaded_record_count == 8


async def test_failed_non_final_flush_does_not_spin() -> None:
    upload = _FakeUpload(delay=0, fail_first=1)
    uploader = _uploader(upload, 20)
    callback = uploader.callback()

    await _feed(callback, range(5))
    assert upload.calls == 1
    assert uploader.uploaded_record_count == 0

    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 5


async def test_failed_final_flush_raises() -> None:
    upload = _FakeUpload(delay=0, fail_first=1)
    uploader = _uploader(upload, 20)
    await uploader.callback()(0, _record())
    with pytest.raises(RuntimeError):
        await uploader.flush_remaining()

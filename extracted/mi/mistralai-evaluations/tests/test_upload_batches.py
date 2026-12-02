from collections.abc import Awaitable, Callable, Iterable
from typing import Any
from unittest.mock import MagicMock

import pytest

from mistralai.evaluations._api import ObservabilityAPIError
from mistralai.evaluations._upload import _StreamingUploader
from mistralai.evaluations.models import EvaluationRunRecord


class _RecordingUpload:
    """Records each batch's record ids; fails the first calls and any batch holding a poisoned id."""

    def __init__(self, fail_first: int = 0, poisoned: set[str] | None = None, error: Exception | None = None) -> None:
        self.fail_first = fail_first
        self.poisoned = poisoned or set()
        self.error = error
        self.calls = 0
        self.attempts: list[list[str]] = []
        self.succeeded: list[list[str]] = []

    async def __call__(self, run_id: str, payload: Any) -> None:
        self.calls += 1
        ids = [r.input_record_id for r in payload.records]
        self.attempts.append(ids)
        if self.calls <= self.fail_first or self.poisoned & set(ids):
            if self.error is not None:
                raise self.error
            msg = "boom"
            raise RuntimeError(msg)
        self.succeeded.append(ids)


def _ids(lo: int, hi: int) -> list[str]:
    return [f"id-{i}" for i in range(lo, hi)]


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


async def _feed(callback: Callable[[int, EvaluationRunRecord], Awaitable[None]], indices: Iterable[int]) -> None:
    for i in indices:
        await callback(i, _record())


async def test_failed_batch_is_retried_as_is_never_merged() -> None:
    upload = _RecordingUpload(fail_first=1)
    uploader = _uploader(upload, 30, batch_size=10)
    callback = uploader.callback()

    await _feed(callback, range(10))
    assert upload.attempts == [_ids(0, 10)]

    await _feed(callback, range(10, 20))
    await uploader.flush_remaining()

    assert upload.attempts == [_ids(0, 10), _ids(0, 10), _ids(10, 20)]
    assert upload.succeeded == [_ids(0, 10), _ids(10, 20)]
    assert uploader.uploaded_record_count == 20


async def test_retry_batch_waits_for_next_full_batch_or_final_flush() -> None:
    upload = _RecordingUpload(fail_first=1)
    uploader = _uploader(upload, 30, batch_size=10)
    callback = uploader.callback()

    await _feed(callback, range(10))
    await _feed(callback, range(10, 14))
    # No full batch is ready yet: no retry attempt, 10..13 stay pending.
    assert upload.calls == 1
    assert upload.succeeded == []
    await uploader.flush_remaining()

    assert upload.succeeded == [_ids(0, 10), _ids(10, 14)]
    assert uploader.uploaded_record_count == 14


async def test_final_flush_sends_failed_batch_first() -> None:
    upload = _RecordingUpload(fail_first=1)
    uploader = _uploader(upload, 30, batch_size=10)
    await _feed(uploader.callback(), range(10))
    uploader._pending.extend((i, _record()) for i in range(10, 14))

    await uploader.flush_remaining()

    assert upload.succeeded == [_ids(0, 10), _ids(10, 14)]
    assert uploader.uploaded_record_count == 14


async def test_transiently_failing_batch_does_not_block_others() -> None:
    upload = _RecordingUpload(poisoned={"id-0"})
    uploader = _uploader(upload, 40, batch_size=10)

    await _feed(uploader.callback(), range(40))

    assert upload.succeeded == [_ids(10, 20), _ids(20, 30), _ids(30, 40)]
    assert uploader.uploaded_record_count == 30

    with pytest.raises(RuntimeError):
        await uploader.flush_remaining()
    assert upload.attempts[-1] == _ids(0, 10)
    assert uploader.uploaded_record_count == 30


async def test_large_flush_chunks_by_max_batch_size() -> None:
    upload = _RecordingUpload()
    uploader = _uploader(upload, 1100, batch_size=2000)
    await _feed(uploader.callback(), range(1100))
    await uploader.flush_remaining()
    assert [len(b) for b in upload.succeeded] == [500, 500, 100]
    assert uploader.uploaded_record_count == 1100


async def test_permanently_rejected_batch_raises_and_nothing_else_is_uploaded() -> None:
    upload = _RecordingUpload(poisoned={"id-0"}, error=ObservabilityAPIError("too large", status_code=422))
    uploader = _uploader(upload, 40, batch_size=10)
    callback = uploader.callback()

    with pytest.raises(ObservabilityAPIError):
        await _feed(callback, range(40))

    assert upload.attempts == [_ids(0, 10)]
    assert upload.succeeded == []
    assert uploader.uploaded_record_count == 0

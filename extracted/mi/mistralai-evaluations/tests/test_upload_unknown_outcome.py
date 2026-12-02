from collections.abc import Sequence
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from mistralai.evaluations._api import ObservabilityAPIError, ObservabilityUnknownOutcomeError
from mistralai.evaluations._upload import _StreamingUploader
from mistralai.evaluations.models import EvaluationRunRecord

OUTPUT_CONFLICT = "EVALUATION_RUN_OUTPUT_RECORD_CONFLICT"
RETRY_CONFLICT = "EVALUATION_RUN_RETRY_CONFLICT"


def _conflict(code: str = OUTPUT_CONFLICT) -> ObservabilityAPIError:
    return ObservabilityAPIError("conflict", status_code=409, error_code=code)


class _Script:
    """Replays one outcome per call: an exception to raise, or None for success."""

    def __init__(self, outcomes: Sequence[Exception | None]) -> None:
        self.outcomes = outcomes
        self.calls = 0
        self.sent: list[int] = []

    async def __call__(self, run_id: str, payload: Any) -> None:
        outcome = self.outcomes[self.calls]
        self.calls += 1
        self.sent.append(len(payload.records))
        if outcome is not None:
            raise outcome


def _uploader(upload: Any, n: int = 10, batch_size: int = 5, **kwargs: Any) -> _StreamingUploader:
    return _StreamingUploader(
        endpoints=MagicMock(),
        run_id="run",
        record_ids=[f"id-{i}" for i in range(n)],
        evaluator_name_to_id={},
        batch_size=batch_size,
        upload_records=upload,
        **kwargs,
    )


async def _feed(uploader: _StreamingUploader, n: int) -> None:
    callback = uploader.callback()
    for i in range(n):
        await callback(i, EvaluationRunRecord(input_record={}))


@pytest.mark.parametrize(
    "first_error",
    [httpx.ReadTimeout("t"), httpx.ConnectError("c"), ObservabilityUnknownOutcomeError("504", status_code=504)],
)
async def test_resend_conflict_after_unknown_outcome_is_accepted_via_callback(first_error: Exception) -> None:
    upload = _Script([first_error, _conflict(), None])
    uploader = _uploader(upload, n=10)
    await _feed(uploader, 5)  # send 1 fails, batch kept
    assert uploader.uploaded_record_count == 0
    await _feed(uploader, 5)  # next full batch: retry (409 accepted) then new batch
    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 10
    assert upload.calls == 3


async def test_resend_conflict_in_final_flush_is_accepted() -> None:
    upload = _Script([httpx.ReadTimeout("t"), _conflict()])
    uploader = _uploader(upload, n=5)
    await _feed(uploader, 5)
    assert uploader.uploaded_record_count == 0
    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 5


async def test_timeout_then_success_counts_once() -> None:
    upload = _Script([httpx.ReadTimeout("t"), None])
    uploader = _uploader(upload, n=5)
    await _feed(uploader, 5)
    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 5


async def test_conflict_on_first_send_is_an_error_final() -> None:
    upload = _Script([_conflict()])
    uploader = _uploader(upload, n=3, batch_size=5)
    await _feed(uploader, 3)
    with pytest.raises(ObservabilityAPIError):
        await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 0


async def test_conflict_on_first_send_is_retried_non_final() -> None:
    upload = _Script([_conflict(), _conflict()])
    uploader = _uploader(upload, n=5)
    await _feed(uploader, 5)
    assert uploader.uploaded_record_count == 0
    with pytest.raises(ObservabilityAPIError):
        await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 0


async def test_other_error_code_after_unknown_outcome_is_an_error() -> None:
    upload = _Script([httpx.ReadTimeout("t"), _conflict("SOMETHING_ELSE")])
    uploader = _uploader(upload, n=5)
    await _feed(uploader, 5)
    with pytest.raises(ObservabilityAPIError):
        await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 0


async def test_non_409_after_unknown_outcome_is_an_error() -> None:
    upload = _Script(
        [httpx.ReadTimeout("t"), ObservabilityAPIError("bad", status_code=400, error_code=OUTPUT_CONFLICT)]
    )
    uploader = _uploader(upload, n=5)
    await _feed(uploader, 5)
    with pytest.raises(ObservabilityAPIError):
        await uploader.flush_remaining()


async def test_unknown_flag_survives_an_intermediate_known_failure() -> None:
    rate_limited = ObservabilityAPIError("429", status_code=429)
    upload = _Script([httpx.ReadTimeout("t"), rate_limited, _conflict()])
    uploader = _uploader(upload, n=5)
    await _feed(uploader, 5)
    # drive one more non-final round manually
    async with uploader._upload_lock:
        await uploader._upload_ready_batches()
    assert uploader.uploaded_record_count == 0
    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 5


async def test_retry_path_uses_its_own_conflict_code() -> None:
    upload = _Script([httpx.ReadTimeout("t"), _conflict(RETRY_CONFLICT)])
    uploader = _uploader(upload, n=5, conflict_error_code=RETRY_CONFLICT)
    await _feed(uploader, 5)
    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 5


async def test_retry_path_rejects_output_record_conflict() -> None:
    upload = _Script([httpx.ReadTimeout("t"), _conflict(OUTPUT_CONFLICT)])
    uploader = _uploader(upload, n=5, conflict_error_code=RETRY_CONFLICT)
    await _feed(uploader, 5)
    with pytest.raises(ObservabilityAPIError):
        await uploader.flush_remaining()


async def test_default_path_rejects_retry_conflict() -> None:
    upload = _Script([httpx.ReadTimeout("t"), _conflict(RETRY_CONFLICT)])
    uploader = _uploader(upload, n=5)
    await _feed(uploader, 5)
    with pytest.raises(ObservabilityAPIError):
        await uploader.flush_remaining()


@pytest.fixture
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    sleep = AsyncMock()
    monkeypatch.setattr("mistralai.evaluations._upload.asyncio.sleep", sleep)
    return sleep


async def test_final_flush_retries_transient_unknown_outcome(no_sleep: AsyncMock) -> None:
    # Fewer records than batch_size: everything goes through the final flush.
    upload = _Script([ObservabilityUnknownOutcomeError("503", status_code=503), None])
    uploader = _uploader(upload, n=3, batch_size=5)
    await _feed(uploader, 3)
    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 3
    assert upload.calls == 2
    assert no_sleep.await_count == 1


async def test_final_flush_retry_accepts_conflict_after_commit(no_sleep: AsyncMock) -> None:
    upload = _Script([httpx.ReadTimeout("t"), _conflict()])
    uploader = _uploader(upload, n=3, batch_size=5)
    await _feed(uploader, 3)
    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 3
    assert upload.calls == 2


async def test_final_flush_gives_up_after_bounded_retries(no_sleep: AsyncMock) -> None:
    errors = [ObservabilityUnknownOutcomeError("504", status_code=504) for _ in range(4)]
    upload = _Script(errors)
    uploader = _uploader(upload, n=3, batch_size=5)
    await _feed(uploader, 3)
    with pytest.raises(ObservabilityUnknownOutcomeError):
        await uploader.flush_remaining()
    assert upload.calls == 4
    assert uploader.uploaded_record_count == 0


async def test_final_flush_does_not_retry_known_failure(no_sleep: AsyncMock) -> None:
    upload = _Script([ObservabilityAPIError("bad", status_code=422)])
    uploader = _uploader(upload, n=3, batch_size=5)
    await _feed(uploader, 3)
    with pytest.raises(ObservabilityAPIError):
        await uploader.flush_remaining()
    assert upload.calls == 1
    no_sleep.assert_not_awaited()


async def test_final_flush_does_not_retry_plain_conflict(no_sleep: AsyncMock) -> None:
    upload = _Script([_conflict()])
    uploader = _uploader(upload, n=3, batch_size=5)
    await _feed(uploader, 3)
    with pytest.raises(ObservabilityAPIError):
        await uploader.flush_remaining()
    assert upload.calls == 1

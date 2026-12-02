from typing import Any

import httpx
import pytest

from mistralai.evaluations._api import ObservabilityAPIError, ObservabilityUnknownOutcomeError
from mistralai.evaluations._upload import _StreamingUploader
from mistralai.evaluations.models import EvaluationRunRecord
from tests.test_upload_unknown_outcome import _conflict, _feed, _Script, _uploader


def _rejection(status_code: int = 422) -> ObservabilityAPIError:
    return ObservabilityAPIError("rejected", status_code=status_code)


@pytest.mark.parametrize("status_code", [400, 403, 413, 422])
async def test_permanent_rejection_raises_from_callback_on_first_send(status_code: int) -> None:
    upload = _Script([_rejection(status_code)])
    uploader = _uploader(upload, n=5)
    with pytest.raises(ObservabilityAPIError) as raised:
        await _feed(uploader, 5)
    assert raised.value.status_code == status_code
    assert upload.calls == 1
    assert uploader.uploaded_record_count == 0


@pytest.mark.parametrize(
    "error",
    [
        _rejection(401),
        _rejection(404),
        _rejection(408),
        _conflict(),
        _rejection(429),
        ObservabilityUnknownOutcomeError("504", status_code=504),
        ObservabilityUnknownOutcomeError("500", status_code=500),
        _rejection(500),
        ObservabilityAPIError("no status"),
        httpx.ReadTimeout("t"),
        httpx.ConnectError("c"),
        RuntimeError("boom"),
    ],
    ids=repr,
)
async def test_transient_failure_is_not_fast_failed_and_is_retried(error: Exception) -> None:
    upload = _Script([error, None, None])
    uploader = _uploader(upload, n=10)
    await _feed(uploader, 5)  # first send fails, batch kept
    assert uploader.uploaded_record_count == 0
    await _feed(uploader, 5)  # next full batch: retry succeeds, then the new batch
    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 10
    assert upload.calls == 3


async def test_permanent_rejection_of_a_retried_batch_raises_from_callback() -> None:
    upload = _Script([_rejection(429), _rejection()])
    uploader = _uploader(upload, n=10)
    await _feed(uploader, 5)
    with pytest.raises(ObservabilityAPIError):
        await _feed(uploader, 5)
    assert upload.calls == 2


@pytest.mark.parametrize(
    "first_error",
    [httpx.ReadTimeout("t"), ObservabilityUnknownOutcomeError("504", status_code=504)],
    ids=repr,
)
async def test_permanent_rejection_after_unknown_outcome_is_kept_for_retry(first_error: Exception) -> None:
    # The first send may have committed: the re-send can be answered by a payload rejection instead of the
    # conflict, so the callback must not abort the run.
    upload = _Script([first_error, _rejection(), None, _conflict()])
    uploader = _uploader(upload, n=10)
    await _feed(uploader, 5)
    await _feed(uploader, 5)  # the re-send is rejected: the callback does not raise, the new batch goes through
    assert uploader.uploaded_record_count == 5
    await uploader.flush_remaining()  # the final re-send is answered by the conflict: already uploaded
    assert uploader.uploaded_record_count == 10
    assert upload.calls == 4


async def test_conflict_after_unknown_outcome_is_still_treated_as_uploaded() -> None:
    upload = _Script([ObservabilityUnknownOutcomeError("504", status_code=504), _conflict(), None])
    uploader = _uploader(upload, n=10)
    await _feed(uploader, 5)
    await _feed(uploader, 5)  # the re-send gets the 409, swallowed as already uploaded, then the new batch
    assert uploader.uploaded_record_count == 10
    assert upload.calls == 3


async def test_conflict_with_other_code_after_unknown_outcome_is_retried_and_raised_at_flush() -> None:
    other = _conflict("SOMETHING_ELSE")
    upload = _Script([httpx.ReadTimeout("t"), other, other, other])
    uploader = _uploader(upload, n=10)
    await _feed(uploader, 5)
    await _feed(uploader, 5)  # the 409 is not fail-fast: the callback does not raise
    assert uploader.uploaded_record_count == 0
    with pytest.raises(ObservabilityAPIError):
        await uploader.flush_remaining()


async def test_later_callbacks_do_nothing_after_a_permanent_rejection() -> None:
    upload = _Script([_rejection()])
    uploader = _uploader(upload, n=10)
    with pytest.raises(ObservabilityAPIError):
        await _feed(uploader, 5)

    callback = uploader.callback()
    for i in range(5, 10):
        await callback(i, EvaluationRunRecord(input_record={}))

    assert upload.calls == 1


async def test_flush_remaining_reraises_the_permanent_rejection_without_uploading() -> None:
    error = _rejection()
    upload = _Script([error])
    uploader = _uploader(upload, n=10)
    with pytest.raises(ObservabilityAPIError):
        await _feed(uploader, 5)

    with pytest.raises(ObservabilityAPIError) as raised:
        await uploader.flush_remaining()

    assert raised.value is error
    assert upload.calls == 1
    assert uploader.uploaded_record_count == 0


async def test_permanent_rejection_in_final_flush_is_raised_once() -> None:
    upload = _Script([_rejection()])
    uploader = _uploader(upload, n=3, batch_size=5)
    await _feed(uploader, 3)  # below the batch size: nothing uploaded yet
    assert upload.calls == 0
    with pytest.raises(ObservabilityAPIError):
        await uploader.flush_remaining()
    assert upload.calls == 1


class _FlakyBatches:
    """Fails the first `failures[id]` sends of the batch starting at that record id, then succeeds."""

    def __init__(self, error: Exception, failures: dict[str, int]) -> None:
        self.error = error
        self.failures = dict(failures)
        self.attempts: dict[str, int] = {}

    async def __call__(self, run_id: str, payload: Any) -> None:
        first_id = payload.records[0].input_record_id
        self.attempts[first_id] = self.attempts.get(first_id, 0) + 1
        if self.attempts[first_id] <= self.failures.get(first_id, 0):
            raise self.error


async def _feed_until_raised(uploader: _StreamingUploader, limit: int = 40) -> ObservabilityAPIError | None:
    """Feed records one by one; every full batch triggers one more attempt of the failed batch."""
    callback = uploader.callback()
    for i in range(limit):
        try:
            await callback(i, EvaluationRunRecord(input_record={}))
        except ObservabilityAPIError as error:
            return error
    return None


@pytest.mark.parametrize("status_code", [401, 404, 408, 429, 500])
async def test_batch_failing_five_times_fails_the_run(status_code: int) -> None:
    upload = _FlakyBatches(_rejection(status_code), {"id-0": 99})
    uploader = _uploader(upload, n=40)

    raised = await _feed_until_raised(uploader)

    assert raised is not None
    assert raised.status_code == status_code
    assert upload.attempts["id-0"] == 5


async def test_batch_failing_fewer_times_than_the_limit_recovers() -> None:
    upload = _FlakyBatches(_rejection(401), {"id-0": 4})
    uploader = _uploader(upload, n=40)

    assert await _feed_until_raised(uploader, limit=40) is None

    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 40
    assert upload.attempts["id-0"] == 5


async def test_failed_attempts_are_counted_per_batch() -> None:
    # Eight failures overall, but never more than four for the same batch.
    upload = _FlakyBatches(_rejection(503), {"id-0": 4, "id-5": 4})
    uploader = _uploader(upload, n=40)

    assert await _feed_until_raised(uploader) is None

    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 40


async def test_max_failed_attempts_env_var_is_honored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MISTRAL_EVAL_UPLOAD_MAX_FAILED_ATTEMPTS", "2")
    upload = _FlakyBatches(_rejection(401), {"id-0": 99})
    uploader = _uploader(upload, n=40)

    assert await _feed_until_raised(uploader) is not None
    assert upload.attempts["id-0"] == 2


@pytest.mark.parametrize("value", ["abc", "0", "-1", "", "2.5"])
async def test_invalid_max_failed_attempts_env_var_falls_back_to_five(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("MISTRAL_EVAL_UPLOAD_MAX_FAILED_ATTEMPTS", value)
    upload = _FlakyBatches(_rejection(401), {"id-0": 99})
    uploader = _uploader(upload, n=40)

    assert await _feed_until_raised(uploader) is not None
    assert upload.attempts["id-0"] == 5


@pytest.mark.parametrize(
    "error",
    [httpx.ReadTimeout("t"), httpx.ConnectError("c"), ObservabilityUnknownOutcomeError("504", status_code=504)],
    ids=repr,
)
async def test_unknown_outcome_batch_is_never_failed_by_the_counter(error: Exception) -> None:
    # The batch may be committed: only the final flush's re-send and conflict check can decide it.
    in_final_flush = False

    async def upload(run_id: str, payload: Any) -> None:
        raise _conflict() if in_final_flush else error

    uploader = _uploader(upload, n=40)

    assert await _feed_until_raised(uploader, limit=40) is None

    in_final_flush = True
    await uploader.flush_remaining()
    assert uploader.uploaded_record_count == 40


async def test_error_stays_sticky_after_the_counter_trips() -> None:
    error = _rejection(401)
    upload = _FlakyBatches(error, {"id-0": 99})
    uploader = _uploader(upload, n=40)
    assert await _feed_until_raised(uploader, limit=30) is error
    attempts = dict(upload.attempts)

    callback = uploader.callback()
    for i in range(30, 35):
        await callback(i, EvaluationRunRecord(input_record={}))
    with pytest.raises(ObservabilityAPIError) as raised:
        await uploader.flush_remaining()

    assert raised.value is error
    assert upload.attempts == attempts

from __future__ import annotations

import asyncio
import contextlib
import os
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any

import structlog
from pydantic.types import JsonValue

from mistralai.evaluations import _http
from mistralai.evaluations._api import (
    _MAX_RETRIES,
    ObservabilityAPIError,
    ObservabilityUnknownOutcomeError,
    _compute_retry_delay,
)
from mistralai.evaluations._endpoints import _ObservabilityEndpoints
from mistralai.evaluations.api_models import (
    BulkCreateOutputRecordsRequest,
    BulkCreateOutputRecordsResponse,
    GenerationRequest,
    OutputRecordRequest,
    PatchFailedOutputRecordsResponse,
    ScoreRequest,
)
from mistralai.evaluations.execution import OnRecordComplete
from mistralai.evaluations.models import EvaluationRunRecord, Generation
from mistralai.evaluations.redaction import Redaction, mask, mask_json
from mistralai.evaluations.utils import serialize_for_json

logger = structlog.get_logger(__name__)

DEFAULT_UPLOAD_BATCH_SIZE = 10
# A finished record waits at most this long before it is uploaded, even when its batch is not full,
# so a run of slow records shows progress in AI Studio. Fast runs fill their batch first and never
# reach it, which caps the extra uploads (each one re-reads the run's scores server-side) to one per
# this delay, per slow run.
UPLOAD_MAX_WAIT_SECONDS = 30.0
OUTPUT_RECORD_CONFLICT_ERROR_CODE = "EVALUATION_RUN_OUTPUT_RECORD_CONFLICT"
RETRY_CONFLICT_ERROR_CODE = "EVALUATION_RUN_RETRY_CONFLICT"
MAX_UPLOAD_BATCH_SIZE = 500  # Server-side limit on BulkCreateOutputRecordsRequest
# The API refuses a request body over about 10 MB (413); the budget leaves room for the envelope.
UPLOAD_BATCH_BYTES = 9_000_000
_MAX_RATIONALE_LENGTH = 5000  # Server-side limit on CreateScoreRequest.rationale

# No re-send can succeed: the payload itself is invalid (400, 413, 422), or the caller is not allowed to
# write (403: missing permission or non-Enterprise organization). Other failures (401, 404, 5xx, ...) can
# be transient during an incident or a deploy, so a batch is retried up to a number of failed attempts
# (default below, override with MISTRAL_EVAL_UPLOAD_MAX_FAILED_ATTEMPTS) before the run fails.
_DEFAULT_UPLOAD_MAX_FAILED_ATTEMPTS = 5
_PERMANENT_REJECTION_STATUS_CODES = frozenset(
    {
        HTTPStatus.BAD_REQUEST,
        HTTPStatus.FORBIDDEN,
        HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
        HTTPStatus.UNPROCESSABLE_ENTITY,
    }
)


def _upload_max_failed_attempts() -> int:
    raw = os.environ.get("MISTRAL_EVAL_UPLOAD_MAX_FAILED_ATTEMPTS")
    if not raw:
        return _DEFAULT_UPLOAD_MAX_FAILED_ATTEMPTS
    try:
        value = int(raw)
    except ValueError:
        return _DEFAULT_UPLOAD_MAX_FAILED_ATTEMPTS
    return value if value >= 1 else _DEFAULT_UPLOAD_MAX_FAILED_ATTEMPTS


_UploadOutputRecords = Callable[
    [str, BulkCreateOutputRecordsRequest],
    Awaitable[BulkCreateOutputRecordsResponse | PatchFailedOutputRecordsResponse],
]


def build_output_record_requests(
    records: Sequence[EvaluationRunRecord],
    record_ids: Sequence[str],
    evaluator_name_to_id: dict[str, str],
) -> list[OutputRecordRequest]:
    return [
        OutputRecordRequest(
            input_record_id=rid,
            metadata=record.metadata,
            generations=[
                GenerationRequest(
                    output=serialize_for_json(gen.output) if gen.output is not None else None,
                    metadata=gen.metadata,
                    status=gen.status,
                    error=gen.error,
                    scores=[
                        ScoreRequest(
                            evaluator_id=evaluator_name_to_id[evaluator_name],
                            value=score.value,
                            rationale=score.rationale[:_MAX_RATIONALE_LENGTH] if score.rationale else score.rationale,
                            metadata=score.metadata,
                            status=score.status,
                            error=score.error,
                        )
                        for evaluator_name, scores in gen.scores.items()
                        for score in scores
                    ],
                )
                for gen in record.generations
            ],
        )
        for rid, record in zip(record_ids, records, strict=True)
    ]


async def redacted_record(record: EvaluationRunRecord, redaction: Redaction) -> EvaluationRunRecord:
    """A copy of ``record`` as AI Studio may see it: the redacted fields left out, the rationales left
    out or masked, exact copies of redacted values masked in the text still sent, then that text
    cleaned by ``redaction.redact_text``. Only what an output record sends is redacted: its input is
    uploaded on its own."""
    secrets = redaction.secrets(record.input_record, [gen.output for gen in record.generations])
    # Every text value the output record sends, in a fixed order, cleaned in one round of calls.
    values: list[JsonValue] = [mask_json(record.metadata, secrets)]
    for gen in record.generations:
        values += [redaction.output_payload(gen.output), mask_json(gen.metadata, secrets), mask(gen.error, secrets)]
        for evaluator_scores in gen.scores.values():
            for score in evaluator_scores:
                rationale, metadata = redaction.score_payload(score.rationale, score.metadata, secrets)
                values += [rationale, metadata, mask(score.error, secrets)]
    cleaned = iter(await redaction.clean(values))

    record_metadata = _as_dict(next(cleaned))
    generations: list[Generation] = []
    for gen in record.generations:
        output, metadata, error = next(cleaned), _as_dict(next(cleaned)), _as_str(next(cleaned))
        scores = {
            name: [
                score.model_copy(
                    update={
                        "rationale": _as_str(next(cleaned)),
                        "metadata": _as_dict(next(cleaned)),
                        "error": _as_str(next(cleaned)),
                    }
                )
                for score in evaluator_scores
            ]
            for name, evaluator_scores in gen.scores.items()
        }
        generations.append(
            gen.model_copy(update={"output": output, "metadata": metadata, "error": error, "scores": scores})
        )
    return record.model_copy(update={"metadata": record_metadata, "generations": generations})


def _as_dict(value: JsonValue) -> dict[str, JsonValue]:
    return value if isinstance(value, dict) else {}


def _as_str(value: JsonValue) -> str | None:
    return value if isinstance(value, str) else None


@dataclass
class _PendingBatch:
    entries: list[tuple[int, EvaluationRunRecord]]
    # Set once a send ended without telling us whether the server applied it.
    outcome_unknown: bool = False
    failed_attempts: int = 0


def _is_unknown_outcome(error: Exception) -> bool:
    return isinstance(error, (*_http.TRANSPORT_ERRORS, ObservabilityUnknownOutcomeError))


def _is_permanent_rejection(error: Exception) -> bool:
    """Whether the server rejected the batch for good (400, 403, 413, 422), which re-sending cannot fix."""
    if not isinstance(error, ObservabilityAPIError) or isinstance(error, ObservabilityUnknownOutcomeError):
        return False
    return error.status_code in _PERMANENT_REJECTION_STATUS_CODES


def _failure_log_fields(batch: _PendingBatch, error: Exception) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "record_indices": [idx for idx, _ in batch.entries],
        "error": repr(error),
        "outcome_unknown": batch.outcome_unknown,
        "failed_attempts": batch.failed_attempts,
    }
    if isinstance(error, ObservabilityAPIError):
        fields["status_code"] = error.status_code
        fields["error_code"] = error.error_code
    return fields


class _StreamingUploader:
    """Accumulates completed output records and flushes them in batches.

    At most one upload is in flight at a time: the backend serializes writes per
    run, so concurrent uploads only queue on its lock and time out.

    A batch is never changed once formed: a failed batch is retried as-is, ahead
    of newer records, and is never merged with them.

    An invalid payload (400, 413 or 422, e.g. a 422 for an oversized field) or a
    refused write (403) can never succeed on a re-send, so it is raised from the
    callback at once, which stops the run before more work is spent. The error is
    then kept: later records are not uploaded and `flush_remaining` raises it again.
    Every other failure (network error, unknown outcome, 5xx, other 4xx such as 401, 404, 408,
    409 or 429, local error) is logged and the batch is retried on a later flush,
    up to `MISTRAL_EVAL_UPLOAD_MAX_FAILED_ATTEMPTS` failed attempts (default 5) for
    the same batch, after which it is raised like an invalid payload. A batch whose
    outcome is unknown is exempt from that limit: the final flush decides it.

    `conflict_error_code` is the 409 error code the upload endpoint answers when
    the batch was already written. Batch writes are atomic and a batch is re-sent
    as-is, so that conflict on a re-send after an unknown outcome (timeout, lost
    response) proves the earlier send committed the whole batch.

    A record also leaves once it has waited ``max_wait`` seconds, even when its
    batch is not full: a background timer uploads every pending record then. An
    error it hits is kept like any other and raised from the next callback or from
    `flush_remaining`. `flush_remaining` lets an upload in flight finish before
    stopping the timer; `aclose` stops it at once, for a run that ends on an error.
    """

    def __init__(
        self,
        endpoints: _ObservabilityEndpoints,
        run_id: str,
        record_ids: Sequence[str],
        evaluator_name_to_id: dict[str, str],
        batch_size: int,
        upload_records: _UploadOutputRecords | None = None,
        conflict_error_code: str = OUTPUT_RECORD_CONFLICT_ERROR_CODE,
        log_event: str = "Uploaded output records batch",
        redaction: Redaction | None = None,
        max_wait: float = UPLOAD_MAX_WAIT_SECONDS,
    ) -> None:
        self._endpoints = endpoints
        self._run_id = run_id
        self._record_ids = record_ids
        self._evaluator_name_to_id = evaluator_name_to_id
        self._batch_size = batch_size
        self._upload_records = upload_records or endpoints.upload_output_records
        self._conflict_error_code = conflict_error_code
        self._log_event = log_event
        self._redaction = redaction
        self._pending: list[tuple[int, EvaluationRunRecord]] = []
        self._retry_batches: list[_PendingBatch] = []
        self._upload_lock = asyncio.Lock()
        self._fatal_error: Exception | None = None
        self._max_failed_attempts = _upload_max_failed_attempts()
        self._max_wait = max_wait
        # When each pending record was queued (monotonic clock), by record index.
        self._queued_at: dict[int, float] = {}
        self._timer: asyncio.Task[None] | None = None
        self._closed = False
        self._wake = asyncio.Event()
        # Set when the timer hit the fatal error: no callback has raised it yet.
        self._fatal_error_unreported = False
        # When the last upload failed transiently (monotonic clock).
        self._last_failure_at = 0.0
        self.uploaded_record_count = 0

    def callback(self) -> OnRecordComplete:
        async def _on_record_complete(index: int, record: EvaluationRunRecord) -> None:
            if self._fatal_error is not None:
                if self._fatal_error_unreported:
                    # The timer hit it: this callback is the first chance to stop the run.
                    self._fatal_error_unreported = False
                    raise self._fatal_error
                # The run is already failing with that error; raising it again from a
                # concurrent sibling would only duplicate it in the task group.
                return
            if self._redaction is not None:
                record = await redacted_record(record, self._redaction)
            self._pending.append((index, record))
            self._queued_at[index] = time.monotonic()
            self._start_timer()
            if len(self._pending) < self._batch_size:
                return
            if self._upload_lock.locked():
                # An upload is in flight: this record goes with the next batch.
                return
            async with self._upload_lock:
                await self._upload_ready_batches()

        return _on_record_complete

    async def flush_remaining(self) -> None:
        await self._stop_timer()
        if self._fatal_error is not None:
            raise self._fatal_error
        async with self._upload_lock:
            while self._pending:
                self._retry_batches.append(self._form_batch())
            while self._retry_batches:
                await self._send_final(self._retry_batches[0])
                self._retry_batches.pop(0)

    async def aclose(self) -> None:
        """Stop the timer at once, without uploading. For a run that ends on an error or is cancelled."""
        self._closed = True
        self._wake.set()
        timer, self._timer = self._timer, None
        if timer is None or timer.done():
            return
        timer.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await timer

    async def _stop_timer(self) -> None:
        """Stop the timer, letting an upload it has in flight finish."""
        self._closed = True
        self._wake.set()
        timer, self._timer = self._timer, None
        if timer is not None:
            await timer

    def _start_timer(self) -> None:
        if self._closed or (self._timer is not None and not self._timer.done()):
            return
        self._timer = asyncio.create_task(self._upload_stale_records())

    async def _upload_stale_records(self) -> None:
        """Upload every pending record once the oldest one has waited ``max_wait`` seconds.

        Runs while records are pending or a failed batch waits for its retry. After
        a failed upload it waits ``max_wait`` again before the next attempt.
        """
        while (self._pending or self._retry_batches) and not self._closed and self._fatal_error is None:
            # A failed batch, and the records behind it, wait ``max_wait`` after the failure.
            due_at = self._last_failure_at + self._max_wait
            if self._pending:
                due_at = max(due_at, self._queued_at[self._pending[0][0]] + self._max_wait)
            wait = due_at - time.monotonic()
            if wait > 0:
                await self._sleep(wait)
                continue
            async with self._upload_lock:
                if self._closed:
                    return
                try:
                    await self._upload_ready_batches(include_partial=True)
                except Exception:
                    # `_try_send` logged it and kept it as the fatal error.
                    self._fatal_error_unreported = True
                    return

    async def _sleep(self, seconds: float) -> None:
        """Sleep, or return early once the uploader closes."""
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self._wake.wait(), seconds)

    async def _upload_ready_batches(self, *, include_partial: bool = False) -> None:
        """Retry failed batches oldest first, then upload new full batches.

        Called when a full batch is queued, or by the timer with ``include_partial``
        to also upload the last, partial batch. A failing batch is attempted once
        per call and does not hold back the new batches. A new batch that fails
        stops the loop and is retried on the next call. Timer failures do not count
        toward the failed-attempts limit: the timer retries every ``max_wait``, so
        counting them would abort a slow run after a short network outage.
        """
        count_failure = not include_partial
        for batch in list(self._retry_batches):
            if not await self._try_send(batch, count_failure=count_failure):
                break
            self._retry_batches.pop(0)
        min_pending = 1 if include_partial else self._batch_size
        while len(self._pending) >= min_pending:
            batch = self._form_batch()
            if not await self._try_send(batch, count_failure=count_failure):
                self._retry_batches.append(batch)
                return

    def _form_batch(self) -> _PendingBatch:
        """Take the oldest pending records, up to the batch size and about ``UPLOAD_BATCH_BYTES``.

        Records that piled up during an upload in flight go in several batches, not one. A record
        larger than the byte budget gets a batch of its own, and the API decides.
        """
        max_records = min(self._batch_size, MAX_UPLOAD_BATCH_SIZE)
        count = 0
        batch_bytes = 0
        for index, record in self._pending[:max_records]:
            record_bytes = self._record_request_bytes(index, record)
            if count and batch_bytes + record_bytes > UPLOAD_BATCH_BYTES:
                break
            count += 1
            batch_bytes += record_bytes
        batch = _PendingBatch(entries=self._pending[:count])
        self._pending = self._pending[count:]
        for index, _ in batch.entries:
            self._queued_at.pop(index, None)
        return batch

    def _record_request_bytes(self, index: int, record: EvaluationRunRecord) -> int:
        (request,) = build_output_record_requests([record], [self._record_ids[index]], self._evaluator_name_to_id)
        return len(request.model_dump_json().encode())

    async def _try_send(self, batch: _PendingBatch, *, count_failure: bool = True) -> bool:
        """Upload one batch. Returns False if it failed transiently (the caller keeps it for a retry).

        Raises on a permanent rejection, or once the batch has failed too many times
        (only failures with ``count_failure`` count).
        """
        try:
            await self._send(batch)
        except Exception as error:
            # After an unknown outcome the batch may already be committed, and the server can answer the
            # re-send with a payload rejection instead of the conflict. Keep it for the final flush to decide.
            if not batch.outcome_unknown and _is_permanent_rejection(error):
                logger.error(
                    "Output records batch upload rejected, aborting",
                    run_id=self._run_id,
                    **_failure_log_fields(batch, error),
                )
                self._fatal_error = error
                raise
            self._last_failure_at = time.monotonic()
            if count_failure:
                batch.failed_attempts += 1
            # An unknown outcome may already be committed: only the final flush's re-send can decide it.
            if not batch.outcome_unknown and batch.failed_attempts >= self._max_failed_attempts:
                logger.error(
                    "Output records batch upload kept failing, aborting",
                    run_id=self._run_id,
                    **_failure_log_fields(batch, error),
                )
                self._fatal_error = error
                raise
            logger.warning(
                "Output records batch upload failed, will retry",
                run_id=self._run_id,
                **_failure_log_fields(batch, error),
            )
            return False
        return True

    async def _send_final(self, batch: _PendingBatch) -> None:
        """Upload one batch during the final flush, re-sending it while its outcome is unknown.

        No later flush will retry it, and re-sending is safe: the conflict answer
        proves the earlier send committed.
        """
        for attempt in range(1, _MAX_RETRIES + 2):
            try:
                await self._send(batch)
                return
            except Exception as error:
                if attempt > _MAX_RETRIES or not _is_unknown_outcome(error):
                    logger.error(
                        "Output records batch upload failed during final flush",
                        run_id=self._run_id,
                        attempt=attempt,
                        **_failure_log_fields(batch, error),
                    )
                    raise
                delay = _compute_retry_delay(attempt)
                logger.warning(
                    "Output records batch upload outcome unknown during final flush, retrying",
                    run_id=self._run_id,
                    attempt=attempt,
                    delay_seconds=round(delay, 2),
                    **_failure_log_fields(batch, error),
                )
                await asyncio.sleep(delay)

    async def _send(self, batch: _PendingBatch) -> None:
        """Upload one batch. Raises if it failed and was not already uploaded."""
        indices = [idx for idx, _ in batch.entries]
        records = [record for _, record in batch.entries]
        batch_record_ids = [self._record_ids[idx] for idx in indices]

        try:
            await self._upload_batch(records, batch_record_ids)
        except Exception as error:
            if _is_unknown_outcome(error):
                batch.outcome_unknown = True
            if not self._is_already_uploaded(batch, error):
                raise
            self.uploaded_record_count += len(batch.entries)
            logger.info(
                "Output records batch already uploaded by a previous attempt",
                run_id=self._run_id,
                record_indices=indices,
            )

    def _is_already_uploaded(self, batch: _PendingBatch, error: Exception) -> bool:
        """Whether `error` is the conflict answer to a re-send of an already committed batch."""
        if not batch.outcome_unknown:
            return False
        if not isinstance(error, ObservabilityAPIError):
            return False
        if error.status_code != HTTPStatus.CONFLICT:
            return False
        return error.error_code == self._conflict_error_code

    async def _upload_batch(
        self,
        records: list[EvaluationRunRecord],
        batch_record_ids: Sequence[str],
    ) -> None:
        payload = BulkCreateOutputRecordsRequest(
            records=build_output_record_requests(records, batch_record_ids, self._evaluator_name_to_id),
        )
        await self._upload_records(self._run_id, payload)
        self.uploaded_record_count += len(records)
        logger.debug(
            self._log_event,
            run_id=self._run_id,
            batch_size=len(records),
        )

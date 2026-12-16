"""Post-Training Quantization (PTQ) LoRA fusion jobs.

Wraps the ``CreatePtqJob``, ``GetPtqJob``, ``ListPtqJobs``, and ``CancelPtqJob``
RPCs on ``RiverService`` to fuse a trained LoRA checkpoint with its base model
into a standalone quantized full-weight inference checkpoint.

Example usage::

    import river_client as river
    from river_client import ptq

    client = river.Client(api_key="...", endpoint="api.river.ai")

    # Data-aware GPTQ fusion (recommended default): pass in-memory token ID
    # sequences (list[list[int]], 2D np.ndarray, or train_step datum dicts),
    # serialized directly to protobuf PtqCalibrationData over gRPC.
    calibration_tokens = [
        tokenizer.encode(text, add_special_tokens=False) for text in sample_texts
    ]
    job = ptq.run_ptq_job(
        client,
        "river://run-id/weights/final",
        mode="gptq",
        calibration=calibration_tokens,
        name="fused-v1",
    )
    print(job.output_uri)

    # Data-free Round-To-Nearest (RTN) fusion
    job = ptq.run_ptq_job(client, "river://run-id/weights/final", mode="rtn")
    print(job.output_uri)
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import math
import operator
import os
import stat
import tempfile
import threading
import time
import uuid
from collections import OrderedDict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, TypeVar

import grpc
import numpy as np

from river_client import client as _client_mod
from river_client._proto import pb2
from river_client.types import (
    Checkpoint,
    RiverConnectionError,
    RiverError,
    RiverTimeoutError,
)

if TYPE_CHECKING:
    from river_client.client import Client

_fcntl: Any
try:
    import fcntl as _fcntl_mod

    _fcntl = _fcntl_mod
except ImportError:  # pragma: no cover - non-POSIX platforms
    _fcntl = None

_T = TypeVar("_T")

CalibrationInput = (
    Sequence[Sequence[int] | np.ndarray | Mapping[str, Any]]
    | np.ndarray
    | str
    | os.PathLike[str]
)

DEFAULT_INLINE_BYTE_LIMIT = 16 * 1024 * 1024

_MAX_INT64 = (1 << 63) - 1
_MAX_IDEMPOTENCY_KEY_LEN = 255
_MAX_LIST_LIMIT = 100
_MAX_UPLOAD_TOTAL_BYTES = 1024 * 1024 * 1024
_MAX_UPLOAD_CHUNK_BYTES = 128 * 1024 * 1024
_MAX_AUTO_UPLOAD_IDEMPOTENCY_CACHE = 512
_MAX_CANDIDATES_PER_SLOT = 64
_IDEMPOTENCY_JOURNAL_DIRNAME = "ptq-idempotency-v1"
_FLOCK_POLL_INTERVAL_SECS = 0.02

# Secondary in-memory mirror / fallback (used if disk entry is removed or unreadable).
# Maps slot_hash -> list[(request_content_digest, upload_id)] (most recent first).
_AUTO_UPLOAD_IDEMPOTENCY_LOCK = threading.Lock()
_AUTO_UPLOAD_IDEMPOTENCY_CACHE: OrderedDict[str, list[tuple[str, str]]] = OrderedDict()


@dataclass
class _SlotLockEntry:
    lock: threading.Lock
    refcount: int = 0


# Refcounted in-process per-slot locks: slot_hash -> _SlotLockEntry.
_SLOT_LOCKS_GUARD = threading.Lock()
_SLOT_LOCKS: dict[str, _SlotLockEntry] = {}

_RETRYABLE_UPLOAD_CHUNK_CODES = frozenset(
    {
        grpc.StatusCode.UNAVAILABLE,
        grpc.StatusCode.DEADLINE_EXCEEDED,
        grpc.StatusCode.ABORTED,
        grpc.StatusCode.RESOURCE_EXHAUSTED,
        grpc.StatusCode.INTERNAL,
    }
)


class PtqMode(StrEnum):
    """Quantization fusion mode for a PTQ job."""

    RTN = "rtn"
    GPTQ = "gptq"

    @classmethod
    def parse(cls, value: PtqMode | str) -> PtqMode:
        """Normalize a :class:`PtqMode` or case-insensitive mode name."""
        if isinstance(value, cls):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized == cls.RTN.value:
                return cls.RTN
            if normalized == cls.GPTQ.value:
                return cls.GPTQ
        raise ValueError(f"Unsupported PTQ mode {value!r}; expected 'rtn' or 'gptq'")


class PtqJobStatus(StrEnum):
    """Lifecycle status of a PTQ job."""

    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def is_terminal(self) -> bool:
        """Whether this status represents a finished job."""
        return self in _TERMINAL_STATUSES


_TERMINAL_STATUSES = frozenset(
    {
        PtqJobStatus.SUCCEEDED,
        PtqJobStatus.FAILED,
        PtqJobStatus.CANCELLED,
    }
)

_MODE_TO_PROTO = {
    PtqMode.RTN: pb2.PTQ_MODE_RTN,
    PtqMode.GPTQ: pb2.PTQ_MODE_GPTQ,
}

_PROTO_TO_MODE = {
    pb2.PTQ_MODE_RTN: PtqMode.RTN,
    pb2.PTQ_MODE_GPTQ: PtqMode.GPTQ,
}

_PROTO_TO_STATUS = {
    pb2.PTQ_JOB_STATUS_QUEUED: PtqJobStatus.QUEUED,
    pb2.PTQ_JOB_STATUS_RUNNING: PtqJobStatus.RUNNING,
    pb2.PTQ_JOB_STATUS_SUCCEEDED: PtqJobStatus.SUCCEEDED,
    pb2.PTQ_JOB_STATUS_FAILED: PtqJobStatus.FAILED,
    pb2.PTQ_JOB_STATUS_CANCELLED: PtqJobStatus.CANCELLED,
}


class PtqJobError(RiverError):
    """Raised when waiting on a PTQ job that ends in ``failed`` or ``cancelled``."""

    def __init__(self, job: PtqJob, message: str | None = None) -> None:
        self.job = job
        if message is None:
            if job.error_message:
                message = (
                    f"PTQ job {job.job_id} {job.status.value}: {job.error_message}"
                )
            else:
                message = f"PTQ job {job.job_id} ended with status {job.status.value}"
        super().__init__(message)


@dataclass(frozen=True)
class PtqOutputCheckpoint:
    """Quantized full-weight inference checkpoint produced by a succeeded PTQ job."""

    checkpoint_id: str
    checkpoint_type: str
    river_path: str
    size_bytes: int = 0
    public: bool = False
    training_run_id: str | None = None
    time: datetime | None = None

    @property
    def path(self) -> str:
        """Alias for ``river_path`` matching :class:`river_client.Checkpoint`."""
        return self.river_path


@dataclass(frozen=True)
class PtqJob:
    """State and result metadata of a PTQ LoRA fusion job."""

    job_id: str
    status: PtqJobStatus
    mode: PtqMode
    base_model: str
    training_run_id: str
    source_checkpoint: str
    output_checkpoint: PtqOutputCheckpoint | None = None
    calibration_tokens: int = 0
    billed_tokens: int = 0
    error_message: str | None = None
    created_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None

    @property
    def is_terminal(self) -> bool:
        """Whether the job has reached a terminal state."""
        return self.status.is_terminal

    @property
    def output_uri(self) -> str | None:
        """``river://`` URI of the output checkpoint, or ``None`` until succeeded."""
        return (
            self.output_checkpoint.river_path
            if self.output_checkpoint is not None
            else None
        )

    def wait(
        self,
        client: Client,
        *,
        poll_interval: float = 10.0,
        timeout: float | None = None,
        raise_on_error: bool = True,
    ) -> PtqJob:
        """Block until this job reaches a terminal state and return the final job."""
        if self.is_terminal:
            if raise_on_error and self.status is not PtqJobStatus.SUCCEEDED:
                raise PtqJobError(self)
            return self
        return wait_for_ptq_job(
            client,
            self.job_id,
            poll_interval=poll_interval,
            timeout=timeout,
            raise_on_error=raise_on_error,
        )


@dataclass(frozen=True)
class PtqJobList:
    """One page of PTQ jobs returned by :func:`list_ptq_jobs`."""

    jobs: list[PtqJob]
    next_page_token: str | None = None


def _timestamp_to_datetime(ts: Any) -> datetime:
    return datetime.fromtimestamp(ts.seconds, tz=timezone.utc) + timedelta(
        microseconds=ts.nanos // 1000
    )


def _checkpoint_from_proto(proto: pb2.Checkpoint) -> PtqOutputCheckpoint:
    return PtqOutputCheckpoint(
        checkpoint_id=proto.checkpoint_id,
        checkpoint_type=proto.checkpoint_type,
        river_path=proto.river_path,
        size_bytes=proto.size_bytes,
        public=proto.public,
        training_run_id=(
            proto.training_run_id if proto.HasField("training_run_id") else None
        ),
        time=_timestamp_to_datetime(proto.time) if proto.HasField("time") else None,
    )


def _job_from_proto(proto: pb2.PtqJob) -> PtqJob:
    status = _PROTO_TO_STATUS.get(proto.status)
    if status is None:
        raise RiverError(f"Unrecognized PTQ job status from server: {proto.status}")
    mode = _PROTO_TO_MODE.get(proto.mode)
    if mode is None:
        raise RiverError(f"Unrecognized PTQ mode from server: {proto.mode}")
    output_checkpoint = (
        _checkpoint_from_proto(proto.output_checkpoint)
        if proto.HasField("output_checkpoint")
        else None
    )
    return PtqJob(
        job_id=proto.job_id,
        status=status,
        mode=mode,
        base_model=proto.base_model,
        training_run_id=proto.training_run_id,
        source_checkpoint=proto.source_checkpoint,
        output_checkpoint=output_checkpoint,
        calibration_tokens=proto.calibration_tokens,
        billed_tokens=proto.billed_tokens,
        error_message=(
            proto.error_message if proto.HasField("error_message") else None
        ),
        created_at=(
            _timestamp_to_datetime(proto.created_at)
            if proto.HasField("created_at")
            else None
        ),
        started_at=(
            _timestamp_to_datetime(proto.started_at)
            if proto.HasField("started_at")
            else None
        ),
        completed_at=(
            _timestamp_to_datetime(proto.completed_at)
            if proto.HasField("completed_at")
            else None
        ),
    )


def _validate_positive_timeout(
    value: float | None, *, name: str = "timeout"
) -> float | None:
    if value is None:
        return None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{name} must be a positive finite number, got {value!r}")
    return float(value)


def _validate_poll_interval(value: float) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
    ):
        raise ValueError(
            f"poll_interval must be a non-negative finite number, got {value!r}"
        )
    return float(value)


def _normalize_source_checkpoint(source_checkpoint: str | Checkpoint) -> str:
    uri = (
        source_checkpoint.path
        if isinstance(source_checkpoint, Checkpoint)
        else source_checkpoint
    )
    if not isinstance(uri, str) or not uri.startswith("river://") or "\x00" in uri:
        raise ValueError(
            f"source_checkpoint must be a river:// checkpoint URI, got {source_checkpoint!r}"
        )
    return uri


def _validate_nonempty_str(value: str, *, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")
    return value


def _validate_name(name: str | None) -> str | None:
    if name is None:
        return None
    if not isinstance(name, str) or not name or "/" in name or "\x00" in name:
        raise ValueError(
            f"name must be a non-empty single path segment without '/', got {name!r}"
        )
    return name


def _validate_idempotency_key(idempotency_key: str | None) -> str:
    if idempotency_key is None:
        return str(uuid.uuid4())
    if (
        not isinstance(idempotency_key, str)
        or not (1 <= len(idempotency_key) <= _MAX_IDEMPOTENCY_KEY_LEN)
        or not all(0x21 <= ord(ch) <= 0x7E for ch in idempotency_key)
    ):
        raise ValueError(
            f"idempotency_key must be 1..={_MAX_IDEMPOTENCY_KEY_LEN} non-whitespace "
            "printable ASCII characters"
        )
    return idempotency_key


def _validate_ttl_seconds(ttl_seconds: int | None) -> int | None:
    if ttl_seconds is None:
        return None
    if (
        isinstance(ttl_seconds, bool)
        or not isinstance(ttl_seconds, int)
        or ttl_seconds < 1
    ):
        raise ValueError(f"ttl_seconds must be a positive integer, got {ttl_seconds!r}")
    return ttl_seconds


def _validate_durable(durable: bool | None) -> bool | None:
    if durable is None:
        return None
    if not isinstance(durable, bool):
        raise ValueError(f"durable must be a bool, got {durable!r}")
    return durable


def _validate_inline_byte_limit(inline_byte_limit: int) -> int:
    if (
        isinstance(inline_byte_limit, bool)
        or not isinstance(inline_byte_limit, int)
        or inline_byte_limit < 0
    ):
        raise ValueError(
            f"inline_byte_limit must be a non-negative integer, got {inline_byte_limit!r}"
        )
    return inline_byte_limit


def _validate_limit(limit: int, *, name: str = "limit") -> int:
    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not (1 <= limit <= _MAX_LIST_LIMIT)
    ):
        raise ValueError(
            f"{name} must be an integer in 1..={_MAX_LIST_LIMIT}, got {limit!r}"
        )
    return limit


def _coerce_token_sequence(
    raw_seq: Any, *, seq_index: int, min_len: int = 2
) -> list[int]:
    if isinstance(
        raw_seq, (str, bytes, bytearray, memoryview, Mapping)
    ) or not isinstance(raw_seq, Iterable):
        raise ValueError(
            f"Calibration sequence {seq_index} must be a sequence of integer token IDs, "
            f"got {type(raw_seq).__name__}"
        )
    ndim = getattr(raw_seq, "ndim", None)
    if ndim is not None and ndim != 1:
        raise ValueError(
            f"Calibration sequence {seq_index} must be 1-dimensional, got {ndim}D"
        )
    tokens: list[int] = []
    for tok in raw_seq:
        if isinstance(tok, bool):
            raise ValueError(
                f"Calibration sequence {seq_index} contains non-integer token {tok!r}"
            )
        try:
            token_id = operator.index(tok)
        except TypeError as exc:
            raise ValueError(
                f"Calibration sequence {seq_index} contains non-integer token {tok!r}"
            ) from exc
        if token_id < 0 or token_id > _MAX_INT64:
            raise ValueError(
                f"Calibration sequence {seq_index} contains out-of-range token id {token_id}"
            )
        tokens.append(token_id)
    if len(tokens) < min_len:
        raise ValueError(
            f"Calibration sequence {seq_index} has {len(tokens)} token(s); "
            f"at least {min_len} tokens are required"
        )
    return tokens


def _varint_size(value: int) -> int:
    return 1 if value == 0 else (value.bit_length() + 6) // 7


def _encoded_chunk_wire_size(chunk: pb2.EncodedTextChunk) -> int:
    # Field 1 (wire type 2) in PtqCalibrationData: 1-byte tag + length varint + payload.
    payload_size = chunk.ByteSize()
    return 1 + _varint_size(payload_size) + payload_size


def _append_calibration_chunk(
    chunks: list[pb2.EncodedTextChunk],
    tokens: list[int],
    accumulated_bytes: int,
    *,
    max_bytes: int,
) -> int:
    chunk = pb2.EncodedTextChunk(tokens=tokens)
    accumulated_bytes += _encoded_chunk_wire_size(chunk)
    if accumulated_bytes > max_bytes:
        raise ValueError(
            f"Serialized PTQ calibration data exceeds the {max_bytes}-byte upload limit "
            f"(reached {accumulated_bytes} bytes at sequence {len(chunks)})"
        )
    chunks.append(chunk)
    return accumulated_bytes


def _extract_model_input_tokens(raw_chunks: Any, *, seq_index: int) -> list[int]:
    if isinstance(
        raw_chunks, (str, bytes, bytearray, memoryview, Mapping)
    ) or not isinstance(raw_chunks, Sequence):
        raise ValueError(
            f"Calibration item {seq_index} 'model_input' must be a sequence of "
            f"text chunk dicts, got {type(raw_chunks).__name__}"
        )
    tokens: list[int] = []
    for chunk_idx, chunk in enumerate(raw_chunks):
        if not isinstance(chunk, Mapping):
            raise ValueError(
                f"Calibration item {seq_index} 'model_input' chunk {chunk_idx} must be "
                f"a dict, got {type(chunk).__name__}"
            )
        chunk_type = chunk.get("type")
        if chunk_type != "text":
            raise ValueError(
                f"Calibration item {seq_index} 'model_input' chunk {chunk_idx} has "
                f"unsupported type {chunk_type!r}; PTQ calibration supports text-only "
                "chunks"
            )
        if "tokens" not in chunk:
            raise ValueError(
                f"Calibration item {seq_index} 'model_input' text chunk {chunk_idx} "
                "must contain a 'tokens' key"
            )
        tokens.extend(
            _coerce_token_sequence(chunk["tokens"], seq_index=seq_index, min_len=0)
        )
    if len(tokens) < 2:
        raise ValueError(
            f"Calibration sequence {seq_index} has {len(tokens)} token(s); "
            "at least 2 tokens are required"
        )
    return tokens


def _extract_mapping_tokens(
    record: Mapping[str, Any],
    *,
    label: str,
    seq_index: int,
    allow_model_input: bool = False,
) -> list[int]:
    has_tokens = "tokens" in record
    has_input_ids = "input_ids" in record
    has_model_input = allow_model_input and "model_input" in record
    present = int(has_tokens) + int(has_input_ids) + int(has_model_input)
    if present > 1:
        if has_tokens and has_input_ids and not has_model_input:
            raise ValueError(
                f"{label} contains both 'tokens' and 'input_ids'; supply only one"
            )
        raise ValueError(
            f"{label} must contain only one of 'tokens', 'input_ids', or 'model_input'"
        )
    if has_tokens:
        return _coerce_token_sequence(record["tokens"], seq_index=seq_index)
    if has_input_ids:
        return _coerce_token_sequence(record["input_ids"], seq_index=seq_index)
    if has_model_input:
        return _extract_model_input_tokens(record["model_input"], seq_index=seq_index)
    if allow_model_input:
        raise ValueError(
            f"{label} must contain a 'tokens', 'input_ids', or 'model_input' key"
        )
    raise ValueError(f"{label} must contain a 'tokens' or 'input_ids' key")


def _load_calibration_jsonl(
    path: Path, *, max_bytes: int
) -> list[pb2.EncodedTextChunk]:
    chunks: list[pb2.EncodedTextChunk] = []
    accumulated_bytes = 0
    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, start=1):
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_no} of {path}: {exc}"
                ) from exc
            if not isinstance(record, dict):
                raise ValueError(
                    f"Expected JSON object on line {line_no} of {path}, "
                    f"got {type(record).__name__}"
                )
            tokens = _extract_mapping_tokens(
                record, label=f"Line {line_no} of {path}", seq_index=len(chunks)
            )
            accumulated_bytes = _append_calibration_chunk(
                chunks, tokens, accumulated_bytes, max_bytes=max_bytes
            )
    return chunks


def _build_calibration_proto(
    calibration: CalibrationInput,
) -> pb2.PtqCalibrationData:
    max_bytes = _MAX_UPLOAD_TOTAL_BYTES
    if isinstance(calibration, (str, os.PathLike)):
        raw_path = os.fspath(calibration)
        if not isinstance(raw_path, str):
            raise ValueError(
                "calibration path must be a str or str PathLike, not bytes"
            )
        chunks = _load_calibration_jsonl(Path(raw_path), max_bytes=max_bytes)
    elif isinstance(calibration, (bytes, bytearray, memoryview, Mapping)):
        raise ValueError(
            "calibration must be a sequence of token-ID sequences, datum dicts, "
            "or a path to a .jsonl file"
        )
    else:
        ndim = getattr(calibration, "ndim", None)
        if not isinstance(calibration, Sequence) and ndim != 2:
            raise ValueError(
                "calibration must be a sequence of token-ID sequences, datum dicts, "
                "or a path to a .jsonl file"
            )
        chunks = []
        accumulated_bytes = 0
        for idx, item in enumerate(calibration):
            if isinstance(item, Mapping):
                tokens = _extract_mapping_tokens(
                    item,
                    label=f"Calibration item {idx}",
                    seq_index=idx,
                    allow_model_input=True,
                )
            else:
                tokens = _coerce_token_sequence(item, seq_index=idx)
            accumulated_bytes = _append_calibration_chunk(
                chunks, tokens, accumulated_bytes, max_bytes=max_bytes
            )
    if not chunks:
        raise ValueError("GPTQ calibration data must contain at least one sequence")
    return pb2.PtqCalibrationData(sequences=chunks)


def _remaining_timeout(deadline: float, context: str) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise RiverTimeoutError(f"{context} timed out")
    return remaining


def _rpc_with_deadline(
    client: Client,
    fn: Callable[[float], _T],
    *,
    context: str,
    timeout: float | None,
    deadline: float | None = None,
) -> _T:
    if deadline is None and timeout is not None:
        deadline = time.monotonic() + timeout
    if deadline is None:
        rpc_timeout = client._timeout
        return client._rpc_with_retry(
            lambda: fn(rpc_timeout),
            context=context,
        )

    max_wait = _remaining_timeout(deadline, context)
    return client._rpc_with_retry(
        lambda: fn(_remaining_timeout(deadline, context)),
        context=context,
        max_wait_secs=max_wait,
    )


def _upload_calibration_bytes(
    client: Client,
    source_checkpoint: str,
    body: bytes,
    *,
    deadline: float | None,
) -> str:
    size = len(body)
    if size == 0:
        raise ValueError("Serialized PTQ calibration data must not be empty")
    if size > _MAX_UPLOAD_TOTAL_BYTES:
        raise ValueError(
            f"Serialized PTQ calibration data is {size} bytes, exceeding the "
            f"{_MAX_UPLOAD_TOTAL_BYTES}-byte upload limit"
        )

    max_chunks = _client_mod._UPLOAD_MAX_CHUNKS
    configured_chunk_bytes = min(
        _client_mod._UPLOAD_CHUNK_BYTES, _MAX_UPLOAD_CHUNK_BYTES
    )
    chunk_bytes = max(configured_chunk_bytes, -(-size // max_chunks))
    chunk_count = -(-size // chunk_bytes)

    stub = client._get_stub()
    metadata = client._get_metadata()
    create_req = pb2.CreateUploadRequest(
        model_id=source_checkpoint,
        total_size=size,
        chunk_count=chunk_count,
    )
    created = _rpc_with_deadline(
        client,
        lambda rpc_timeout: stub.CreateUpload(
            create_req,
            metadata=metadata,
            timeout=rpc_timeout,
        ),
        context="Creating PTQ calibration upload session",
        timeout=None,
        deadline=deadline,
    )

    upload_id = created.upload_id
    parallelism = max(
        1,
        min(
            chunk_count,
            _client_mod._UPLOAD_PARALLELISM,
            created.max_parallelism or _client_mod._UPLOAD_PARALLELISM,
        ),
    )
    stubs = client._get_upload_stubs(parallelism)
    body_view = memoryview(body)
    retries = max(1, _client_mod._UPLOAD_CHUNK_RETRIES) if client._enable_retries else 1
    chunk_timeout_cap = _client_mod._UPLOAD_CHUNK_TIMEOUT_SECS

    def send_chunk(index: int) -> None:
        chunk = pb2.UploadChunkRequest(
            upload_id=upload_id,
            chunk_index=index,
            data=bytes(body_view[index * chunk_bytes : (index + 1) * chunk_bytes]),
        )
        for attempt in range(retries):
            attempt_timeout = chunk_timeout_cap
            if deadline is not None:
                attempt_timeout = min(
                    chunk_timeout_cap,
                    _remaining_timeout(
                        deadline, f"Uploading PTQ calibration chunk {index}"
                    ),
                )
            try:
                stubs[index % parallelism].UploadChunk(
                    chunk,
                    metadata=metadata,
                    timeout=attempt_timeout,
                )
                return
            except grpc.RpcError as error:
                code_fn = getattr(error, "code", None)
                code = code_fn() if callable(code_fn) else None
                if code not in _RETRYABLE_UPLOAD_CHUNK_CODES or attempt + 1 == retries:
                    raise RiverConnectionError.from_grpc_error(
                        error, f"Uploading PTQ calibration chunk {index}"
                    ) from None
                sleep_for = min(2.0 * (attempt + 1), 8.0)
                if deadline is not None:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise RiverTimeoutError(
                            f"Uploading PTQ calibration chunk {index} timed out"
                        ) from None
                    sleep_for = min(sleep_for, remaining)
                time.sleep(sleep_for)

    if chunk_count == 1:
        send_chunk(0)
    else:
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=min(chunk_count, 2 * parallelism)
        ) as pool:
            list(pool.map(send_chunk, range(chunk_count)))

    return upload_id


def _auto_upload_slot_hash(client: Client, idempotency_key: str) -> str:
    """Compute a privacy-preserving SHA-256 slot key for an idempotency scope.

    Never writes raw API keys, raw idempotency keys, or raw endpoints to disk.
    """
    endpoint = str(getattr(client, "_endpoint", ""))
    port = int(getattr(client, "_port", 0))
    use_ssl = bool(getattr(client, "_use_ssl", False))
    api_key = str(getattr(client, "_api_key", ""))
    auth_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()

    hasher = hashlib.sha256()
    hasher.update(b"ptq_idempotency_slot_v1\0")
    hasher.update(endpoint.encode("utf-8"))
    hasher.update(b"\0")
    hasher.update(str(port).encode("ascii"))
    hasher.update(b"\0")
    hasher.update(b"1" if use_ssl else b"0")
    hasher.update(b"\0")
    hasher.update(auth_hash.encode("ascii"))
    hasher.update(b"\0")
    hasher.update(idempotency_key.encode("utf-8"))
    return hasher.hexdigest()


def _compute_auto_upload_content_digest(
    *,
    source_uri: str,
    mode: PtqMode,
    name: str | None,
    ttl_seconds: int | None,
    durable: bool | None,
    serialized_calibration: bytes,
) -> str:
    hasher = hashlib.sha256()
    hasher.update(b"ptq_client_auto_upload_v1\0")
    hasher.update(source_uri.encode("utf-8"))
    hasher.update(b"\0")
    hasher.update(mode.value.encode("utf-8"))
    hasher.update(b"\0")
    hasher.update((name or "").encode("utf-8"))
    hasher.update(b"\0")
    if ttl_seconds is not None:
        hasher.update(b"\x01")
        hasher.update(ttl_seconds.to_bytes(8, "little", signed=True))
    else:
        hasher.update(b"\x00")
    effective_durable = True if durable is None else durable
    hasher.update(b"\x01" if effective_durable else b"\x00")
    hasher.update(hashlib.sha256(serialized_calibration).digest())
    return hasher.hexdigest()


def _best_effort_chmod(path: Path, mode: int) -> None:
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def _ensure_private_dir(path: Path) -> bool:
    try:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        _best_effort_chmod(path, 0o700)
        return os.access(path, os.W_OK | os.X_OK)
    except OSError:
        return False


def _resolve_idempotency_journal_root() -> Path | None:
    """Locate or create the private per-user PTQ idempotency journal directory."""
    env_cache = os.environ.get("RIVER_CLIENT_CACHE_DIR", "").strip()
    if env_cache:
        primary = Path(env_cache) / _IDEMPOTENCY_JOURNAL_DIRNAME
    else:
        xdg_cache = os.environ.get("XDG_CACHE_HOME", "").strip()
        if xdg_cache:
            primary = Path(xdg_cache) / "river-client" / _IDEMPOTENCY_JOURNAL_DIRNAME
        else:
            primary = (
                Path.home() / ".cache" / "river-client" / _IDEMPOTENCY_JOURNAL_DIRNAME
            )

    if _ensure_private_dir(primary):
        return primary

    # Fallback for environments with a read-only $HOME (e.g., containers).
    getuid = getattr(os, "getuid", None)
    uid = getuid() if callable(getuid) else 0
    temp_base = Path(tempfile.gettempdir()) / f"river-client-{uid}"
    try:
        try:
            os.mkdir(temp_base, 0o700)
        except FileExistsError:
            pass
        st = os.lstat(temp_base)
        if not stat.S_ISDIR(st.st_mode):
            return None
        if callable(getuid) and st.st_uid != uid:
            return None
        _best_effort_chmod(temp_base, 0o700)
        fallback = temp_base / _IDEMPOTENCY_JOURNAL_DIRNAME
        if _ensure_private_dir(fallback):
            return fallback
    except OSError:
        return None
    return None


def _journal_bucket_dir(root: Path, slot_hash: str) -> Path:
    bucket = root / slot_hash[:2]
    bucket.mkdir(mode=0o700, exist_ok=True)
    _best_effort_chmod(bucket, 0o700)
    return bucket


def _store_memory_auto_upload_candidates(
    slot_hash: str, candidates: list[tuple[str, str]]
) -> None:
    with _AUTO_UPLOAD_IDEMPOTENCY_LOCK:
        if candidates:
            _AUTO_UPLOAD_IDEMPOTENCY_CACHE[slot_hash] = list(candidates)
            _AUTO_UPLOAD_IDEMPOTENCY_CACHE.move_to_end(slot_hash)
            while (
                len(_AUTO_UPLOAD_IDEMPOTENCY_CACHE) > _MAX_AUTO_UPLOAD_IDEMPOTENCY_CACHE
            ):
                _AUTO_UPLOAD_IDEMPOTENCY_CACHE.popitem(last=False)
        else:
            _AUTO_UPLOAD_IDEMPOTENCY_CACHE.pop(slot_hash, None)


def _lookup_memory_auto_upload_candidates(slot_hash: str) -> list[tuple[str, str]]:
    with _AUTO_UPLOAD_IDEMPOTENCY_LOCK:
        entry = _AUTO_UPLOAD_IDEMPOTENCY_CACHE.get(slot_hash)
        if entry is not None:
            _AUTO_UPLOAD_IDEMPOTENCY_CACHE.move_to_end(slot_hash)
            return list(entry)
        return []


def _parse_journal_candidates(parsed: Any) -> list[tuple[str, str]]:
    if not isinstance(parsed, dict):
        return []
    candidates: list[tuple[str, str]] = []
    seen_digests: set[str] = set()
    raw_candidates = parsed.get("candidates")
    if isinstance(raw_candidates, list):
        for item in raw_candidates:
            if not isinstance(item, dict):
                continue
            digest = item.get("content_digest")
            upload_id = item.get("upload_id")
            if (
                isinstance(digest, str)
                and isinstance(upload_id, str)
                and upload_id
                and digest not in seen_digests
            ):
                seen_digests.add(digest)
                candidates.append((digest, upload_id))
    else:
        # Backwards-compatible support for single-entry journal files.
        digest = parsed.get("content_digest")
        upload_id = parsed.get("upload_id")
        if isinstance(digest, str) and isinstance(upload_id, str) and upload_id:
            candidates.append((digest, upload_id))
    return candidates[:_MAX_CANDIDATES_PER_SLOT]


def _read_auto_upload_candidates(
    root: Path | None, slot_hash: str
) -> list[tuple[str, str]]:
    if root is not None:
        entry_path = root / slot_hash[:2] / f"{slot_hash}.json"
        parsed: Any = None
        try:
            raw = entry_path.read_text(encoding="utf-8")
            parsed = json.loads(raw)
        except (OSError, ValueError):
            parsed = None
        candidates = _parse_journal_candidates(parsed)
        if candidates:
            _store_memory_auto_upload_candidates(slot_hash, candidates)
            return candidates
    return _lookup_memory_auto_upload_candidates(slot_hash)


def _lookup_auto_upload_id(
    root: Path | None, slot_hash: str, content_digest: str
) -> str | None:
    for digest, upload_id in _read_auto_upload_candidates(root, slot_hash):
        if digest == content_digest:
            return upload_id
    return None


def _write_journal_candidates_atomic(
    root: Path, slot_hash: str, candidates: list[tuple[str, str]]
) -> None:
    bucket = _journal_bucket_dir(root, slot_hash)
    entry_path = bucket / f"{slot_hash}.json"
    tmp_path = (
        bucket
        / f".{slot_hash}.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex[:8]}.tmp"
    )
    payload = json.dumps(
        {
            "candidates": [
                {"content_digest": digest, "upload_id": upload_id}
                for digest, upload_id in candidates
            ],
            "updated_at": time.time(),
        }
    ).encode("utf-8")
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(tmp_path, flags, 0o600)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        _best_effort_chmod(tmp_path, 0o600)
        os.replace(tmp_path, entry_path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _record_auto_upload_candidate(
    root: Path | None,
    slot_hash: str,
    content_digest: str,
    upload_id: str,
) -> None:
    if root is None:
        raise RiverError(
            "Failed to persist PTQ idempotency journal before submitting "
            "CreatePtqJob: no writable cache directory available"
        )
    existing = _read_auto_upload_candidates(root, slot_hash)
    updated = [
        (content_digest, upload_id),
        *(item for item in existing if item[0] != content_digest),
    ][:_MAX_CANDIDATES_PER_SLOT]
    try:
        _write_journal_candidates_atomic(root, slot_hash, updated)
    except OSError as err:
        raise RiverError(
            f"Failed to persist PTQ idempotency journal before submitting "
            f"CreatePtqJob: {err}"
        ) from err
    _store_memory_auto_upload_candidates(slot_hash, updated)


@contextmanager
def _acquire_idempotency_slot_lock(
    slot_hash: str,
    root: Path | None,
    *,
    deadline: float | None,
) -> Iterator[None]:
    """Serialize automatic-upload creation and admission per idempotency slot.

    Coordinates both concurrent threads in this process (via a refcounted
    per-slot ``threading.Lock``) and concurrent processes on the same host
    (via POSIX ``fcntl.flock`` on ``<root>/<slot[:2]>/<slot>.lock``).
    """
    with _SLOT_LOCKS_GUARD:
        entry = _SLOT_LOCKS.get(slot_hash)
        if entry is None:
            entry = _SlotLockEntry(lock=threading.Lock())
            _SLOT_LOCKS[slot_hash] = entry
        entry.refcount += 1
        slot_lock = entry.lock

    thread_locked = False
    lock_fd: int | None = None
    file_locked = False
    try:
        if deadline is None:
            slot_lock.acquire()
            thread_locked = True
        else:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not slot_lock.acquire(timeout=remaining):
                raise RiverTimeoutError(
                    "Timed out waiting for concurrent PTQ creation with the same idempotency_key"
                )
            thread_locked = True

        if _fcntl is not None and root is not None:
            try:
                bucket = _journal_bucket_dir(root, slot_hash)
                lock_path = bucket / f"{slot_hash}.lock"
                flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
                lock_fd = os.open(lock_path, flags, 0o600)
            except OSError:
                lock_fd = None

            if lock_fd is not None:
                try:
                    if deadline is None:
                        _fcntl.flock(lock_fd, _fcntl.LOCK_EX)
                        file_locked = True
                    else:
                        while True:
                            try:
                                _fcntl.flock(lock_fd, _fcntl.LOCK_EX | _fcntl.LOCK_NB)
                                file_locked = True
                                break
                            except BlockingIOError:
                                remaining = deadline - time.monotonic()
                                if remaining <= 0:
                                    raise RiverTimeoutError(
                                        "Timed out waiting for concurrent PTQ creation "
                                        "with the same idempotency_key"
                                    ) from None
                                time.sleep(min(_FLOCK_POLL_INTERVAL_SECS, remaining))
                except OSError:
                    # Non-locking filesystem (e.g., certain network mounts): proceed with thread lock.
                    pass

        yield
    finally:
        if lock_fd is not None:
            if file_locked and _fcntl is not None:
                try:
                    _fcntl.flock(lock_fd, _fcntl.LOCK_UN)
                except OSError:
                    pass
            try:
                os.close(lock_fd)
            except OSError:
                pass
        if thread_locked:
            slot_lock.release()
        with _SLOT_LOCKS_GUARD:
            entry.refcount -= 1
            if entry.refcount == 0 and _SLOT_LOCKS.get(slot_hash) is entry:
                del _SLOT_LOCKS[slot_hash]


def _is_expired_or_missing_upload_error(
    error: RiverConnectionError, upload_id: str
) -> bool:
    details = error.details or ""
    if error.status_code == "NOT_FOUND" and upload_id in details:
        return True
    if (
        error.status_code == "FAILED_PRECONDITION"
        and "upload incomplete" in details.lower()
    ):
        return True
    return False


def create_ptq_job(
    client: Client,
    source_checkpoint: str | Checkpoint,
    *,
    mode: PtqMode | str = PtqMode.GPTQ,
    calibration: CalibrationInput | None = None,
    calibration_upload_id: str | None = None,
    name: str | None = None,
    idempotency_key: str | None = None,
    ttl_seconds: int | None = None,
    durable: bool | None = None,
    inline_byte_limit: int = DEFAULT_INLINE_BYTE_LIMIT,
    timeout: float | None = None,
) -> PtqJob:
    """Create a Post-Training Quantization (PTQ) LoRA fusion job.

    Args:
        client: Connected :class:`river_client.Client`.
        source_checkpoint: Owned LoRA checkpoint URI (``river://<run_id>/...``)
            or :class:`river_client.Checkpoint`.
        mode: ``"gptq"`` (data-aware, default) or ``"rtn"`` (data-free).
        calibration: For ``mode="gptq"``, in-memory tokenized calibration data
            serialized directly to protobuf ``PtqCalibrationData`` over gRPC:
            a sequence of token-ID sequences (``list[list[int]]`` or 1D
            ``np.ndarray`` elements), a 2D ``np.ndarray`` of token IDs, or a
            sequence of ``train_step``-style datum dicts each containing
            ``"input_ids"``, ``"tokens"``, or text-only ``"model_input"``
            chunks (as emitted by ``renderer.build_training_example(...).to_dict()``).
            Each sequence must have at least 2 non-negative integer tokens.
            Forbidden for ``mode="rtn"``.
        calibration_upload_id: Pre-uploaded ``PtqCalibrationData`` upload ID for
            ``mode="gptq"``. Mutually exclusive with ``calibration`` and
            forbidden for ``mode="rtn"``.
        name: Optional checkpoint name (single path segment, no ``"/"``).
        idempotency_key: Optional caller-supplied idempotency key. When omitted,
            a fresh UUID is generated so transient transport retries are safe.
        ttl_seconds: Optional output checkpoint lifetime from completion in
            seconds (positive integer).
        durable: Optional durability flag (defaults to server default ``True``).
        inline_byte_limit: Maximum serialized ``PtqCalibrationData`` byte size
            sent inline in ``CreatePtqJobRequest``. Larger payloads are uploaded
            automatically via ``CreateUpload`` + parallel ``UploadChunk``.
        timeout: Optional total timeout in seconds covering calibration upload
            and job creation. Defaults to ``client._timeout`` per RPC.

    Returns:
        The created (or idempotently replayed) :class:`PtqJob`.
    """
    source_uri = _normalize_source_checkpoint(source_checkpoint)
    parsed_mode = PtqMode.parse(mode)
    validated_name = _validate_name(name)
    validated_key = _validate_idempotency_key(idempotency_key)
    validated_ttl = _validate_ttl_seconds(ttl_seconds)
    validated_durable = _validate_durable(durable)
    validated_inline_limit = _validate_inline_byte_limit(inline_byte_limit)
    validated_timeout = _validate_positive_timeout(timeout)

    if parsed_mode is PtqMode.RTN:
        if calibration is not None or calibration_upload_id is not None:
            raise ValueError(
                "calibration and calibration_upload_id must not be provided when mode='rtn'"
            )
    else:
        if (calibration is None) == (calibration_upload_id is None):
            raise ValueError(
                "mode='gptq' requires exactly one of calibration or calibration_upload_id"
            )
        if calibration_upload_id is not None:
            _validate_nonempty_str(calibration_upload_id, name="calibration_upload_id")

    cal_proto = (
        _build_calibration_proto(calibration) if calibration is not None else None
    )

    deadline = (
        time.monotonic() + validated_timeout if validated_timeout is not None else None
    )

    request = pb2.CreatePtqJobRequest(
        source_checkpoint=source_uri,
        mode=_MODE_TO_PROTO[parsed_mode],
        idempotency_key=validated_key,
    )
    if validated_name is not None:
        request.name = validated_name
    if validated_ttl is not None:
        request.ttl_seconds = validated_ttl
    if validated_durable is not None:
        request.durable = validated_durable

    stub = client._get_stub()
    metadata = client._get_metadata()

    def _submit() -> pb2.PtqJob:
        return _rpc_with_deadline(
            client,
            lambda rpc_timeout: stub.CreatePtqJob(
                request,
                metadata=metadata,
                timeout=rpc_timeout,
            ),
            context="Creating PTQ job",
            timeout=None,
            deadline=deadline,
        )

    if cal_proto is not None and cal_proto.ByteSize() > validated_inline_limit:
        serialized_calibration = cal_proto.SerializeToString()
        if idempotency_key is not None:
            slot_hash = _auto_upload_slot_hash(client, validated_key)
            content_digest = _compute_auto_upload_content_digest(
                source_uri=source_uri,
                mode=parsed_mode,
                name=validated_name,
                ttl_seconds=validated_ttl,
                durable=validated_durable,
                serialized_calibration=serialized_calibration,
            )
            journal_root = _resolve_idempotency_journal_root()
            with _acquire_idempotency_slot_lock(
                slot_hash, journal_root, deadline=deadline
            ):
                reused_upload_id = _lookup_auto_upload_id(
                    journal_root, slot_hash, content_digest
                )
                if reused_upload_id is not None:
                    request.calibration_upload_id = reused_upload_id
                    try:
                        response = _submit()
                    except RiverConnectionError as error:
                        if _is_expired_or_missing_upload_error(error, reused_upload_id):
                            if journal_root is None:
                                raise RiverError(
                                    "Failed to persist PTQ idempotency journal before "
                                    "submitting CreatePtqJob: no writable cache "
                                    "directory available"
                                ) from None
                            fresh_upload_id = _upload_calibration_bytes(
                                client,
                                source_uri,
                                serialized_calibration,
                                deadline=deadline,
                            )
                            _record_auto_upload_candidate(
                                journal_root,
                                slot_hash,
                                content_digest,
                                fresh_upload_id,
                            )
                            request.calibration_upload_id = fresh_upload_id
                            response = _submit()
                        else:
                            raise
                else:
                    if journal_root is None:
                        raise RiverError(
                            "Failed to persist PTQ idempotency journal before "
                            "submitting CreatePtqJob: no writable cache directory available"
                        )
                    upload_id = _upload_calibration_bytes(
                        client,
                        source_uri,
                        serialized_calibration,
                        deadline=deadline,
                    )
                    _record_auto_upload_candidate(
                        journal_root, slot_hash, content_digest, upload_id
                    )
                    request.calibration_upload_id = upload_id
                    response = _submit()
            return _job_from_proto(response)

        upload_id = _upload_calibration_bytes(
            client,
            source_uri,
            serialized_calibration,
            deadline=deadline,
        )
        request.calibration_upload_id = upload_id
        return _job_from_proto(_submit())

    if cal_proto is not None:
        request.calibration.CopyFrom(cal_proto)
    elif calibration_upload_id is not None:
        request.calibration_upload_id = calibration_upload_id

    return _job_from_proto(_submit())


def get_ptq_job(
    client: Client,
    job_id: str,
    *,
    timeout: float | None = None,
) -> PtqJob:
    """Fetch the current state of a PTQ job."""
    validated_job_id = _validate_nonempty_str(job_id, name="job_id")
    validated_timeout = _validate_positive_timeout(timeout)

    stub = client._get_stub()
    metadata = client._get_metadata()
    request = pb2.GetPtqJobRequest(job_id=validated_job_id)
    response = _rpc_with_deadline(
        client,
        lambda rpc_timeout: stub.GetPtqJob(
            request,
            metadata=metadata,
            timeout=rpc_timeout,
        ),
        context=f"Fetching PTQ job {validated_job_id}",
        timeout=validated_timeout,
    )
    return _job_from_proto(response)


def list_ptq_jobs(
    client: Client,
    *,
    training_run_id: str | None = None,
    limit: int = 50,
    page_token: str | None = None,
    timeout: float | None = None,
) -> PtqJobList:
    """List PTQ jobs owned by the authenticated user (newest first)."""
    if training_run_id is not None:
        _validate_nonempty_str(training_run_id, name="training_run_id")
    validated_limit = _validate_limit(limit, name="limit")
    if page_token is not None and not isinstance(page_token, str):
        raise ValueError(f"page_token must be a string, got {page_token!r}")
    validated_timeout = _validate_positive_timeout(timeout)

    stub = client._get_stub()
    metadata = client._get_metadata()
    request = pb2.ListPtqJobsRequest(
        training_run_id=training_run_id or "",
        limit=validated_limit,
        page_token=page_token or "",
    )
    response = _rpc_with_deadline(
        client,
        lambda rpc_timeout: stub.ListPtqJobs(
            request,
            metadata=metadata,
            timeout=rpc_timeout,
        ),
        context="Listing PTQ jobs",
        timeout=validated_timeout,
    )
    return PtqJobList(
        jobs=[_job_from_proto(job) for job in response.jobs],
        next_page_token=response.next_page_token or None,
    )


def iter_ptq_jobs(
    client: Client,
    *,
    training_run_id: str | None = None,
    page_size: int = 50,
    timeout: float | None = None,
) -> Iterator[PtqJob]:
    """Iterate across all pages of PTQ jobs owned by the authenticated user."""
    if training_run_id is not None:
        _validate_nonempty_str(training_run_id, name="training_run_id")
    validated_page_size = _validate_limit(page_size, name="page_size")
    validated_timeout = _validate_positive_timeout(timeout)

    def _paginate() -> Iterator[PtqJob]:
        token: str | None = None
        while True:
            page = list_ptq_jobs(
                client,
                training_run_id=training_run_id,
                limit=validated_page_size,
                page_token=token,
                timeout=validated_timeout,
            )
            yield from page.jobs
            if page.next_page_token is None or page.next_page_token == token:
                return
            token = page.next_page_token

    return _paginate()


def cancel_ptq_job(
    client: Client,
    job_id: str,
    *,
    timeout: float | None = None,
) -> PtqJob:
    """Cancel a queued or running PTQ job (idempotent if already cancelled)."""
    validated_job_id = _validate_nonempty_str(job_id, name="job_id")
    validated_timeout = _validate_positive_timeout(timeout)

    stub = client._get_stub()
    metadata = client._get_metadata()
    request = pb2.CancelPtqJobRequest(job_id=validated_job_id)
    response = _rpc_with_deadline(
        client,
        lambda rpc_timeout: stub.CancelPtqJob(
            request,
            metadata=metadata,
            timeout=rpc_timeout,
        ),
        context=f"Cancelling PTQ job {validated_job_id}",
        timeout=validated_timeout,
    )
    return _job_from_proto(response)


def wait_for_ptq_job(
    client: Client,
    job_id: str,
    *,
    poll_interval: float = 10.0,
    timeout: float | None = None,
    raise_on_error: bool = True,
) -> PtqJob:
    """Poll a PTQ job until it reaches a terminal state.

    Args:
        client: Connected :class:`river_client.Client`.
        job_id: PTQ job identifier.
        poll_interval: Seconds to sleep between polls.
        timeout: Optional maximum seconds to wait before raising
            :class:`river_client.RiverTimeoutError`.
        raise_on_error: When ``True`` (default), raises :class:`PtqJobError` if
            the job finishes in ``failed`` or ``cancelled``.

    Returns:
        The terminal :class:`PtqJob`.
    """
    validated_job_id = _validate_nonempty_str(job_id, name="job_id")
    validated_interval = _validate_poll_interval(poll_interval)
    validated_timeout = _validate_positive_timeout(timeout)

    deadline = (
        time.monotonic() + validated_timeout if validated_timeout is not None else None
    )
    last_status: PtqJobStatus | None = None

    while True:
        rpc_timeout: float | None = None
        if deadline is not None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                status_note = (
                    f"still {last_status.value}"
                    if last_status is not None
                    else "did not complete"
                )
                raise RiverTimeoutError(
                    f"PTQ job {validated_job_id} {status_note} after {validated_timeout:g}s",
                    request_id=validated_job_id,
                )
            rpc_timeout = min(client._timeout, remaining)

        try:
            job = get_ptq_job(client, validated_job_id, timeout=rpc_timeout)
        except RiverConnectionError as error:
            if (
                deadline is not None
                and error.status_code == "DEADLINE_EXCEEDED"
                and time.monotonic() >= deadline
            ):
                status_note = (
                    f"still {last_status.value}"
                    if last_status is not None
                    else "did not complete"
                )
                raise RiverTimeoutError(
                    f"PTQ job {validated_job_id} {status_note} after {validated_timeout:g}s",
                    request_id=validated_job_id,
                ) from None
            raise

        last_status = job.status
        if job.is_terminal:
            if raise_on_error and job.status is not PtqJobStatus.SUCCEEDED:
                raise PtqJobError(job)
            return job

        if deadline is not None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RiverTimeoutError(
                    f"PTQ job {validated_job_id} still {job.status.value} "
                    f"after {validated_timeout:g}s",
                    request_id=validated_job_id,
                )
            time.sleep(min(validated_interval, remaining))
        else:
            time.sleep(validated_interval)


def run_ptq_job(
    client: Client,
    source_checkpoint: str | Checkpoint,
    *,
    mode: PtqMode | str = PtqMode.GPTQ,
    calibration: CalibrationInput | None = None,
    calibration_upload_id: str | None = None,
    name: str | None = None,
    idempotency_key: str | None = None,
    ttl_seconds: int | None = None,
    durable: bool | None = None,
    inline_byte_limit: int = DEFAULT_INLINE_BYTE_LIMIT,
    poll_interval: float = 10.0,
    timeout: float | None = None,
    create_timeout: float | None = None,
    raise_on_error: bool = True,
) -> PtqJob:
    """Create a PTQ job and wait until it reaches a terminal state.

    Convenience wrapper combining :func:`create_ptq_job` and
    :func:`wait_for_ptq_job`. For ``mode="gptq"``, pass in-memory tokenized
    calibration sequences (``list[list[int]]``, a 2D ``np.ndarray``, or
    ``train_step``-style datum dicts containing ``"input_ids"``, ``"tokens"``,
    or text-only ``"model_input"`` chunks), which are serialized directly to
    protobuf ``PtqCalibrationData`` over gRPC (with automatic parallel chunked
    upload above ``inline_byte_limit``).

    Args:
        client: Connected :class:`river_client.Client`.
        source_checkpoint: Owned LoRA checkpoint URI (``river://<run_id>/...``)
            or :class:`river_client.Checkpoint`.
        mode: ``"gptq"`` (data-aware, default) or ``"rtn"`` (data-free).
        calibration: In-memory calibration sequences, 2D ``np.ndarray``, or
            datum dicts for ``mode="gptq"``. Forbidden for ``mode="rtn"``.
        calibration_upload_id: Pre-uploaded ``PtqCalibrationData`` upload ID
            for ``mode="gptq"``. Mutually exclusive with ``calibration``.
        name: Optional output checkpoint name (single path segment, no ``"/"``).
        idempotency_key: Optional caller-supplied idempotency key.
        ttl_seconds: Optional output checkpoint lifetime from completion in
            seconds.
        durable: Optional durability flag (defaults to server default ``True``).
        inline_byte_limit: Maximum inline ``PtqCalibrationData`` payload size
            in bytes before switching to automatic parallel chunked upload.
        poll_interval: Seconds to sleep between status polls.
        timeout: Optional total seconds covering job creation and polling before
            raising :class:`river_client.RiverTimeoutError`.
        create_timeout: Optional cap in seconds for the creation/upload phase.
        raise_on_error: When ``True`` (default), raises :class:`PtqJobError` if
            the job finishes in ``failed`` or ``cancelled``.

    Returns:
        The terminal :class:`PtqJob`.
    """
    validated_interval = _validate_poll_interval(poll_interval)
    validated_timeout = _validate_positive_timeout(timeout)
    validated_create_timeout = _validate_positive_timeout(
        create_timeout, name="create_timeout"
    )

    deadline = (
        time.monotonic() + validated_timeout if validated_timeout is not None else None
    )
    if validated_create_timeout is not None:
        effective_create_timeout: float | None = (
            min(validated_create_timeout, validated_timeout)
            if validated_timeout is not None
            else validated_create_timeout
        )
    elif validated_timeout is not None:
        effective_create_timeout = min(client._timeout, validated_timeout)
    else:
        effective_create_timeout = None

    job = create_ptq_job(
        client,
        source_checkpoint,
        mode=mode,
        calibration=calibration,
        calibration_upload_id=calibration_upload_id,
        name=name,
        idempotency_key=idempotency_key,
        ttl_seconds=ttl_seconds,
        durable=durable,
        inline_byte_limit=inline_byte_limit,
        timeout=effective_create_timeout,
    )
    if job.is_terminal:
        if raise_on_error and job.status is not PtqJobStatus.SUCCEEDED:
            raise PtqJobError(job)
        return job

    wait_timeout = validated_timeout
    if deadline is not None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RiverTimeoutError(
                f"PTQ job {job.job_id} still {job.status.value} "
                f"after {validated_timeout:g}s",
                request_id=job.job_id,
            )
        wait_timeout = remaining

    return wait_for_ptq_job(
        client,
        job.job_id,
        poll_interval=validated_interval,
        timeout=wait_timeout,
        raise_on_error=raise_on_error,
    )


__all__ = [
    "DEFAULT_INLINE_BYTE_LIMIT",
    "PtqJob",
    "PtqJobError",
    "PtqJobList",
    "PtqJobStatus",
    "PtqMode",
    "PtqOutputCheckpoint",
    "cancel_ptq_job",
    "create_ptq_job",
    "get_ptq_job",
    "iter_ptq_jobs",
    "list_ptq_jobs",
    "run_ptq_job",
    "wait_for_ptq_job",
]

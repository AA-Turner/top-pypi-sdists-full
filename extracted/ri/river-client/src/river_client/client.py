"""River API client implementation."""

from __future__ import annotations

import asyncio
import concurrent.futures
import datetime
from functools import partial, wraps
import inspect
from collections.abc import (
    Callable,
    Generator,
    Iterable,
    Iterator,
    Mapping,
    Sequence,
)
from dataclasses import dataclass
import json as _json
import logging
import math
import os
import re
import threading
import tempfile
import time
import uuid
import warnings
import weakref
from pathlib import Path
from typing import Any, Literal, cast
from urllib.error import HTTPError, URLError
from urllib.request import Request as _UrlRequest
from urllib.request import urlopen as _urlopen

import grpc
import numpy as np

from river_client import __version__
from river_client.capacity import CapacityStatus, _CapacityMonitor
from river_client.losses import LOSS_NAME as CUSTOM_LOSS_NAME
from river_client.losses import CustomLoss, Loss
from river_client._nested_codec import encoded_size as _nested_encoded_size
from river_client._nested_codec import from_bytes as _nested_from_bytes
from river_client._nested_codec import to_bytes as _nested_to_bytes
from river_client._nested_codec import write_into as _nested_write_into
from river_client._proto import pb2, pb2_grpc
from river_client.images import (
    Image,
    ImageHandle,
    ImageUploads,
    ImageStore,
    image_handles,
    map_images,
)
from river_client import _native_request, _run_metrics
from river_client.sampling import (
    PendingSamplingBatch,
    TransportOptions,
    _submission_request,
    submit_batch,
)
from river_client.tokenizers import load_tokenizer
from river_client import _env_overrides, _resumable_upload
from river_client.types import (
    AuthenticationError,
    ChatCompleteResult,
    Checkpoint,
    Deployment,
    DeploymentReplicas,
    ExpertRouting,
    ForwardResult,
    ImportReport,
    LoraConfig,
    ModelNotFoundError,
    OptimStepResult,
    PolicyVersion,
    PolicySpan,
    PendingOp,
    PendingSample,
    RiverConnectionError,
    RiverError,
    RiverTimeoutError,
    Sample,
    SessionHeartbeatError,
    ServerCapabilities,
    _ROUTING_CHUNKS_FEATURE,
    _MAX_ROUTING_HANDLE_BYTES,
    _RoutingChunksUnsupported,
    _restore_chunk_start,
    _routing_chunk_list_bytes,
    TrainingDataArtifact,
    TrainingDataAttestation,
    AttestedTrainingDataArtifact,
    TopLogprobs,
    failed_operation_error,
)

_SERVICE_CONFIG = _json.dumps(
    {
        "methodConfig": [
            {
                "name": [{"service": "river.api.v1.RiverService"}],
                "retryPolicy": {
                    "maxAttempts": 5,
                    "initialBackoff": "0.5s",
                    "maxBackoff": "8s",
                    "backoffMultiplier": 2,
                    "retryableStatusCodes": ["UNAVAILABLE"],
                },
            }
        ],
    }
)

# Identifier this SDK sends on every request — as `x-river-client` gRPC
# metadata and HTTP header, as the channel's user-agent prefix, and as
# `CreateSessionRequest.sdk_version` — so the server can attribute traffic
# to an exact client version for deprecation tracking. The server matches
# it against an allowlist of released versions (`KNOWN_RIVER_CLIENTS` in
# river-api-server's client_info.rs); keep the format
# `river-client-python/<version>`.
_CLIENT_IDENTIFIER = f"river-client-python/{__version__}"

# gRPC Core represents finite message limits as signed 32-bit integers. This
# is the largest finite client-side value; the River server enforces 2 GiB.
_GRPC_MAX_MESSAGE_SIZE_BYTES = 2 * 1024 * 1024 * 1024 - 1

# The upload API accepts an assembled body up to and including 1 GiB.
# Larger requests split at datum boundaries into gradient-accumulation
# sub-batches; the RL trainer pipelines them within its pending-request limit.
_FORWARD_BACKWARD_SUB_BATCH_BYTES = 1024 * 1024 * 1024

# A request's resolved size: its datums' encoded sizes (inline images
# included) plus each distinct image handle once. A datum's encoded size plus
# every handle occurrence in it has the same limit.
_MAX_RESOLVED_REQUEST_BYTES = 2 * 1024 * 1024 * 1024 - 64 * 1024 * 1024

_FORWARD_BACKWARD_SUM_METRIC_KEYS = frozenset(
    {
        "loss_sum",
        "opsd_objective_sum",
        "num_tokens",
        "weight_sum",
        "policy_loss_sum",
        "ratio_sum",
        "log_ratio_sum",
        "entropy_sum",
        "num_response",
        "clip_count",
        "trunc_count",
        "quad_penalty_sum",
        "ref_kl_k3_sum",
        "ref_kl_penalty_sum",
        "kl_weight_sum",
        "echo_loss_sum",
        "echo_penalty_sum",
        "echo_weight_sum",
        "num_echo_tokens",
        "echo_policy_overlap_count",
        "ce_loss_sum",
        "kl_loss_sum",
        "num_ce_tokens",
        "num_kl_tokens",
        "moe/expert_capping_ratio_sum",
        "moe/expert_capping_layer_count",
        "moe/expert_capping_dropped_pairs_sum",
        "moe/expert_capping_token_pairs_sum",
        "moe/routing_contributor_count",
        "moe/dropless_routing_contributor_count",
        "moe/routing_expected_contributor_count",
    }
)

_FORWARD_BACKWARD_MAX_METRIC_KEYS = frozenset({"moe/expert_capping_ratio_max"})


class _ForwardBackwardNeedsSubBatches(RiverError):
    """Preflight rejection with byte-sized slices; no RPC or sequence reserved."""

    def __init__(self, message: str, sub_batch_slices: tuple[slice, ...]):
        super().__init__(message)
        self.sub_batch_slices = sub_batch_slices


def _routing_capture_unavailable(error: RiverConnectionError) -> bool:
    # These are the server's two pre-admission ENOENT responses, not a general
    # FAILED_PRECONDITION retry. Shape/model errors and execution failures must
    # remain errors. Match the wire protocol until it has a structured reason.
    if error.status_code != "FAILED_PRECONDITION":
        return False
    details = error.details or ""
    return (
        details == "routing capture expired before admission"
        or re.fullmatch(
            r"data\[\d+\]: routing handle failed the compatibility check "
            r'\(routing reference "[0-9a-fA-F-]{36}" expired or was never persisted '
            r"— re-sample the affected prompts\)",
            details,
        )
        is not None
    )


# An API server that predates routing chunk lists reads one as a single
# handle and rejects it before admission: with the first text as a handle it
# cannot parse, and for a custom loss with the second when the list is longer
# than a single handle may be.
_CHUNK_LIST_UNREADABLE = "routing handle is not a valid routing token"
_CHUNK_LIST_TOO_LONG = (
    "routing reference must be a nonempty UTF-8 byte vector, at most "
    f"{_MAX_ROUTING_HANDLE_BYTES} bytes"
)


def _routing_chunks_unreadable(
    error: RiverConnectionError, piece: _ForwardBackwardPiece
) -> bool:
    """Whether the server refused ``piece`` because it cannot read the
    routing chunk lists it carries. A request without one keeps the error."""
    details = error.details or ""
    if error.status_code == "FAILED_PRECONDITION":
        return _CHUNK_LIST_UNREADABLE in details and piece.carries_routing_chunks()
    if error.status_code == "INVALID_ARGUMENT":
        return _CHUNK_LIST_TOO_LONG in details and piece.carries_routing_chunks(
            longer_than=_MAX_ROUTING_HANDLE_BYTES
        )
    return False


def _resolved_request_size(
    field_sizes: Iterable[int], datum_handles: Iterable[dict[str, int]]
) -> int:
    """A request's encoded datums plus each distinct handle's bytes."""
    handles: dict[str, int] = {}
    for datum in datum_handles:
        handles.update(datum)
    return sum(field_sizes) + sum(handles.values())


def _measured_field(
    field_size: int, index: int, handles: Iterable[tuple[str, int]]
) -> tuple[int, dict[str, int]]:
    """A datum's field size and distinct image handles, refused when no
    request can carry it. ``handles`` lists each image handle occurrence."""
    distinct: dict[str, int] = {}
    handle_bytes = 0
    for handle, byte_count in handles:
        distinct[handle] = byte_count
        handle_bytes += byte_count
    # Each occurrence counts; this also bounds the datum's distinct handles.
    resolved_size = field_size + handle_bytes
    if resolved_size > _MAX_RESOLVED_REQUEST_BYTES:
        raise RiverError(
            f"forward_backward data[{index}] is {resolved_size} bytes once its "
            "image handles resolve (each occurrence of a repeated handle "
            f"counts); the server accepts at most {_MAX_RESOLVED_REQUEST_BYTES} "
            "per datum. A datum is never split across requests, so reduce its "
            "images."
        )
    return field_size, distinct


def _image_handles(sample: dict) -> list[tuple[str, int]]:
    """Each image handle occurrence in a datum's chunks: (id, bytes)."""
    return [
        (chunk["data"].id, chunk["data"].byte_count)
        for chunk in sample.get("model_input") or ()
        if chunk["type"] == "image" and isinstance(chunk["data"], ImageHandle)
    ]


def _measure_datum(sample: dict, index: int) -> tuple[int, dict[str, int]]:
    """Return a sample's ``ForwardBackwardInput.data`` wire size and handles.

    The handles map each distinct image handle ID to its size. Raise before
    any request is sent when the datum cannot fit a request alone: a single
    datum is never split across requests.
    """
    payload_size = _nested_encoded_size(_wire_datum(sample))
    field_size = _length_delimited_field_size(
        _length_delimited_field_size(payload_size)
    )
    # _wire_datum has validated every image chunk's data.
    return _measured_field(field_size, index, _image_handles(sample))


@dataclass(frozen=True)
class _ForwardBackwardRequestPlan:
    """Exact and conservative request sizes plus per-datum wire sizes.

    ``datum_handles`` maps each datum's distinct image handles to their sizes;
    a request must also fit the server's resolved request limit.
    """

    static_input_size: int
    datum_field_sizes: tuple[int, ...]
    total_size: int
    maximum_total_size: int
    datum_handles: tuple[dict[str, int], ...]

    @property
    def needs_sub_batches(self) -> bool:
        """Whether the request exceeds the upload or resolved request limit."""
        return (
            self.maximum_total_size > _FORWARD_BACKWARD_SUB_BATCH_BYTES
            or _resolved_request_size(self.datum_field_sizes, self.datum_handles)
            > _MAX_RESOLVED_REQUEST_BYTES
        )

    def sub_batch_slices(
        self, request: pb2.ForwardBackwardRequest
    ) -> tuple[slice, ...]:
        """Partition measured datums without retaining their encoded payloads.

        Validate the whole batch before any submission, including a single
        oversized datum at the end. Reserve maximum-width sequence IDs so
        later submissions cannot outgrow these boundaries. Each sub-batch also
        fits the resolved request limit, which every datum fits alone.
        """
        slices = []
        start, size = 0, 0
        handles: set[str] = set()
        handle_bytes = 0
        for index, datum_size in enumerate(self.datum_field_sizes):
            datum_handles = self.datum_handles[index]
            added_handle_bytes = sum(
                count
                for handle, count in datum_handles.items()
                if handle not in handles
            )
            candidate = _forward_backward_request_size(
                request,
                static_input_size=self.static_input_size,
                datum_field_size=size + datum_size,
                maximum_sequence_id_size=True,
            )
            if (
                candidate > _FORWARD_BACKWARD_SUB_BATCH_BYTES
                or size + datum_size + handle_bytes + added_handle_bytes
                > _MAX_RESOLVED_REQUEST_BYTES
            ):
                if index > start:
                    slices.append(slice(start, index))
                start, size = index, 0
                handles, handle_bytes = set(), 0
                added_handle_bytes = sum(datum_handles.values())
                if (
                    _forward_backward_request_size(
                        request,
                        static_input_size=self.static_input_size,
                        datum_field_size=datum_size,
                        maximum_sequence_id_size=True,
                    )
                    > _FORWARD_BACKWARD_SUB_BATCH_BYTES
                ):
                    raise RiverError(
                        "A single forward_backward datum exceeds the client "
                        f"sub-batch limit of {_FORWARD_BACKWARD_SUB_BATCH_BYTES} bytes"
                    )
            size += datum_size
            handles.update(datum_handles)
            handle_bytes += added_handle_bytes
        slices.append(slice(start, len(self.datum_field_sizes)))
        return tuple(slices)


def _protobuf_varint_size(value: int) -> int:
    """Return the encoded size of a non-negative protobuf varint."""
    size = 1
    while value >= 1 << 7:
        value >>= 7
        size += 1
    return size


def _length_delimited_field_size(payload_size: int) -> int:
    """Return the wire size of a one-byte-tag length-delimited field."""
    return 1 + _protobuf_varint_size(payload_size) + payload_size


def _forward_backward_input_without_data(
    source_input: pb2.ForwardBackwardInput,
) -> pb2.ForwardBackwardInput:
    """Copy every configured input field except datum payloads.

    Use the descriptor rather than a hand-maintained list so a newly added
    ForwardBackwardInput option is carried into every sub-batch automatically.
    """
    copied_input = pb2.ForwardBackwardInput()
    for field, value in source_input.ListFields():
        if field.name == "data":
            continue
        copied_value = getattr(copied_input, field.name)
        if field.is_repeated:
            if (
                field.message_type is not None
                and field.message_type.GetOptions().map_entry
            ):
                if field.message_type.fields_by_name["value"].message_type is None:
                    copied_value.update(value)
                else:
                    # Message-valued map entries are copied in place.
                    for key, entry in value.items():
                        copied_value[key].CopyFrom(entry)
            else:
                copied_value.extend(value)
        elif field.message_type is not None:
            copied_value.CopyFrom(value)
        else:
            setattr(copied_input, field.name, value)
    return copied_input


def _forward_backward_request_size(
    request: pb2.ForwardBackwardRequest,
    *,
    static_input_size: int,
    datum_field_size: int,
    maximum_sequence_id_size: bool = False,
) -> int:
    """Calculate request bytes without serializing its datum list.

    Both message fields that wrap the input and each datum field have one-byte
    tags in the River protocol. ``static_input_size`` is the encoded size of
    the input without ``data``; ``datum_field_size`` includes the data field's
    tag and length prefix for every included datum.
    """
    envelope = pb2.ForwardBackwardRequest()
    envelope.CopyFrom(request)
    envelope.ClearField("forward_backward_input")
    envelope.ClearField("upload_id")
    if maximum_sequence_id_size:
        envelope.seq_id = (1 << 63) - 1
    elif request.HasField("seq_id"):
        envelope.seq_id = request.seq_id
    input_size = static_input_size + datum_field_size
    return envelope.ByteSize() + _length_delimited_field_size(input_size)


def _forward_backward_request_plan(
    request: pb2.ForwardBackwardRequest,
    datums: Iterable[tuple[int, dict[str, int]]],
) -> _ForwardBackwardRequestPlan:
    """Plan a request from its datums' measurements (see ``_measure_datum``)."""
    source_input = request.forward_backward_input
    if source_input.data:
        raise ValueError("forward/backward request plan requires an input without data")
    static_input_size = source_input.ByteSize()
    measured = tuple(datums)
    datum_field_sizes = tuple(size for size, _ in measured)
    total_size = _forward_backward_request_size(
        request,
        static_input_size=static_input_size,
        datum_field_size=sum(datum_field_sizes),
    )
    maximum_total_size = _forward_backward_request_size(
        request,
        static_input_size=static_input_size,
        datum_field_size=sum(datum_field_sizes),
        maximum_sequence_id_size=True,
    )
    return _ForwardBackwardRequestPlan(
        static_input_size=static_input_size,
        datum_field_sizes=datum_field_sizes,
        total_size=total_size,
        maximum_total_size=maximum_total_size,
        datum_handles=tuple(handles for _, handles in measured),
    )


def _wire_datum(sample: dict) -> dict:
    """Return the Nested value a training sample is encoded as.

    See ``Session._encode_datum`` for the two accepted sample forms.
    """
    if "model_input" in sample:
        return _chunked_wire_datum(sample)
    return _flat_wire_datum(sample)


def _flat_wire_datum(sample: dict) -> dict:
    """Encode the legacy flat (text-only) training datum.

    Each value is converted to a numpy array (with dtype inference
    on Python lists) so Nested produces compact array payloads.
    """
    input_ids = sample.get("input_ids")
    if input_ids is None:
        raise ValueError(
            "Sample must have 'input_ids' (or 'model_input' for multimodal samples)"
        )

    datum_dict: dict = {}
    for key, value in sample.items():
        if value is None:
            continue
        if isinstance(value, (bytes, bytearray, memoryview)):
            # Nested has no native ``bytes`` type and ``np.array(b)``
            # produces a ``|S<N>`` dtype the codec rejects. Convert
            # to a 1-D ``uint8`` array (mirroring the image-chunks
            # workaround); the worker side calls ``.tobytes()`` to
            # recover the original bytes.
            value = np.frombuffer(bytes(value), dtype=np.uint8)
        elif not isinstance(value, np.ndarray):
            if isinstance(value, list):
                # Infer dtype from the first scalar leaf: float →
                # float32, else int64.  Descend through nesting so a
                # 2-D list (e.g. top-K cross_entropy ``weights`` of
                # shape [T, K]) is typed by its elements, not
                # mis-bucketed to int64 (which would silently
                # truncate fractional weights to zero).
                leaf = value[0] if value else None
                while isinstance(leaf, list):
                    leaf = leaf[0] if leaf else None
                if isinstance(leaf, float):
                    value = np.array(value, dtype=np.float32)
                else:
                    value = np.array(value, dtype=np.int64)
            else:
                value = np.array(value)
        datum_dict[key] = value

    if not isinstance(datum_dict["input_ids"], np.ndarray):
        datum_dict["input_ids"] = np.array(datum_dict["input_ids"], dtype=np.int64)

    if "attention_mask" not in datum_dict:
        datum_dict["attention_mask"] = np.ones_like(datum_dict["input_ids"])

    return datum_dict


def _chunked_wire_datum(sample: dict) -> dict:
    """Encode a multimodal (chunked) training datum.

    ``model_input`` is a list of dicts that the Nested codec walks
    natively (``_TAG_LIST`` of ``_TAG_DICT``). ``ImageChunk.data``
    is converted from ``bytes`` to a 1-D ``uint8`` array since
    Nested has no native ``bytes`` type; the worker reconstitutes
    the bytes via ``.tobytes()`` before handing them to PIL.
    """
    chunks = sample["model_input"]
    if not isinstance(chunks, list):
        raise ValueError(
            f"'model_input' must be a list of chunk dicts; got {type(chunks)!r}"
        )

    wire_chunks: list[dict] = []
    for idx, chunk in enumerate(chunks):
        if not isinstance(chunk, dict) or "type" not in chunk:
            raise ValueError(
                f"chunk[{idx}] must be a dict with a 'type' field; got {chunk!r}"
            )
        ctype = chunk["type"]
        if ctype == "text":
            tokens = chunk.get("tokens")
            if tokens is None:
                raise ValueError(f"text chunk[{idx}] missing 'tokens'")
            wire_chunks.append(
                {
                    "type": "text",
                    "tokens": np.asarray(tokens, dtype=np.int64),
                }
            )
        elif ctype == "image":
            data = chunk.get("data")
            if isinstance(data, ImageHandle):
                wire_data = {"image_handle": data.id}
            elif isinstance(data, (bytes, bytearray)):
                wire_data = {"data": np.frombuffer(bytes(data), dtype=np.uint8)}
            elif isinstance(data, np.ndarray) and data.dtype == np.uint8:
                wire_data = {"data": data}
            else:
                raise ValueError(
                    f"image chunk[{idx}] 'data' must be bytes or "
                    f"uint8 ndarray; got {type(data)!r}"
                )
            fmt = chunk.get("format", "png")
            raw_expected = chunk.get("expected_tokens")
            if (
                isinstance(raw_expected, np.ndarray)
                and raw_expected.dtype.kind in "iu"
                and raw_expected.size == 1
            ):
                raw_expected = int(raw_expected.reshape(-1)[0])
            if (
                raw_expected is None
                or isinstance(raw_expected, bool)
                or not isinstance(raw_expected, (int, np.integer))
            ):
                raise ValueError(
                    f"image chunk[{idx}] requires positive 'expected_tokens' "
                    "(use renderer.image_chunk(...) or len(prompt_token_ids) - "
                    "sum(text chunk lengths) from sample(return_prompt_token_ids=True)); "
                    f"got {raw_expected!r}"
                )
            expected = int(raw_expected)
            if expected <= 0:
                raise ValueError(
                    f"image chunk[{idx}] requires positive 'expected_tokens', "
                    f"got {expected}"
                )
            wire_chunks.append(
                {
                    "type": "image",
                    **wire_data,
                    "format": str(fmt),
                    "expected_tokens": np.asarray(expected, dtype=np.int64),
                }
            )
        else:
            raise ValueError(
                f"chunk[{idx}] has unsupported type {ctype!r} "
                "(expected 'text' or 'image')"
            )

    datum_dict: dict = {"model_input": wire_chunks}
    for key, value in sample.items():
        if key == "model_input" or value is None:
            continue
        if isinstance(value, (bytes, bytearray, memoryview)):
            value = np.frombuffer(bytes(value), dtype=np.uint8)
        elif not isinstance(value, np.ndarray):
            if isinstance(value, list):
                # Restored matrix columns are nested lists, as in the flat encoder.
                leaf = value[0] if value else None
                while isinstance(leaf, list):
                    leaf = leaf[0] if leaf else None
                if isinstance(leaf, float):
                    value = np.array(value, dtype=np.float32)
                else:
                    value = np.array(value, dtype=np.int64)
            else:
                value = np.array(value)
        datum_dict[key] = value

    return datum_dict


def _datum_field_size(wire: dict) -> int:
    """Wire size of the ``ForwardBackwardInput.data`` entry that holds ``wire``."""
    return _length_delimited_field_size(
        _length_delimited_field_size(_nested_encoded_size(wire))
    )


def _put_varint(view: memoryview, offset: int, value: int) -> int:
    while value >= 1 << 7:
        view[offset] = (value & 0x7F) | 0x80
        value >>= 7
        offset += 1
    view[offset] = value
    return offset + 1


class _CallerStepFailed(Exception):
    """A caller's step inside a submission failed; ``__cause__`` is its
    error."""


def _caller_step(step: Callable[[], None]) -> Callable[[], None]:
    """``step``, its failure told apart from the submission's own."""

    def run() -> None:
        try:
            step()
        except BaseException as error:
            raise _CallerStepFailed() from error

    return run


class _NativeBodyUnavailable(Exception):
    """Rust could not build a request body; its Python datums can."""


def _native_body_failed(error: Exception) -> None:
    _native_request.stats["python_bodies"] += 1
    _logger.warning(
        "Building a backward request in Rust failed (%s); building it in Python",
        error,
    )


def _data_changed() -> RiverError:
    return RiverError(
        "forward_backward data changed while the request was being prepared"
    )


# Tags of the length-delimited fields a serialized request is assembled from:
# ForwardBackwardRequest.forward_backward_input (3), ForwardBackwardInput.data
# (1) and Datum.data (1).
_INPUT_FIELD_TAG = 3 << 3 | 2
_DATA_FIELD_TAG = 1 << 3 | 2


@dataclass
class _ForwardBackwardPiece:
    """One forward/backward request whose datums are encoded only when sent.

    ``request`` holds every setting except the data; callers may change its
    sequence ID and ``init_gradients`` before sending. Each sample is encoded
    once, directly into the outgoing message or buffer, so the request is never
    held both as raw samples and as an encoded copy.
    """

    request: pb2.ForwardBackwardRequest
    data: Sequence[dict]
    datum_field_sizes: tuple[int, ...]
    strip_routing: bool = False

    @property
    def size(self) -> int:
        return _forward_backward_request_size(
            self.request,
            static_input_size=self.request.forward_backward_input.ByteSize(),
            datum_field_size=sum(self.datum_field_sizes),
        )

    @property
    def native(self) -> bool:
        """Whether Rust builds this request (``_native_request``)."""
        return isinstance(self.data, _native_request.NativeData)

    def without_routing(self) -> _ForwardBackwardPiece:
        """The same request with trainer-computed routing and no flip metric."""
        request = pb2.ForwardBackwardRequest()
        request.CopyFrom(self.request)
        request.forward_backward_input.force_routing_replay = ""
        request.forward_backward_input.compute_expert_flip_metric = False
        if self.native:
            data = self.data.without_routing()
            return _ForwardBackwardPiece(request, data, data.field_sizes())
        piece = _ForwardBackwardPiece(request, self.data, (), strip_routing=True)
        piece.datum_field_sizes = tuple(
            _datum_field_size(piece._wire(sample)) for sample in self.data
        )
        return piece

    def carries_routing_chunks(self, longer_than: int = 0) -> bool:
        """Whether a datum of this request sends a routing chunk list of
        more than ``longer_than`` bytes.

        Builds datums until it finds one, so call it only to explain a
        rejected request.
        """
        if self.strip_routing or (self.native and not self.data.routing):
            return False
        data = self.data.python if self.native else self.data
        return any(
            isinstance(sample, dict)
            and _routing_chunk_list_bytes(sample.get("expert_routing_handle"))
            > longer_than
            for sample in data
        )

    def envelope(self) -> tuple[bytes, bytes, bytes]:
        """The request's serialized fields before its input, the input's
        fields other than its datums, and the request's fields after it."""
        head = pb2.ForwardBackwardRequest()
        tail = pb2.ForwardBackwardRequest()
        for field, value in self.request.ListFields():
            if field.number != 3:
                setattr(head if field.number < 3 else tail, field.name, value)
        return (
            head.SerializeToString(),
            self.request.forward_backward_input.SerializeToString(),
            tail.SerializeToString(),
        )

    def _native_body(self) -> bytes:
        if len(self.data) != len(self.datum_field_sizes) or (
            tuple(self.datum_field_sizes) != self.data.field_sizes()
        ):
            raise _data_changed()
        try:
            return self.data.batch.encode(*self.envelope())
        except _native_request.module().BuildError as error:
            # The Python datums make the same bytes.
            _native_body_failed(error)
            return bytes(self.python().serialize())

    def python(self) -> _ForwardBackwardPiece:
        """This request with its datums built in Python."""
        if not self.native:
            return self
        return _ForwardBackwardPiece(
            self.request,
            list(self.data.python),
            self.datum_field_sizes,
            strip_routing=not self.data.routing,
        )

    def message(self) -> pb2.ForwardBackwardRequest:
        if self.native:
            return pb2.ForwardBackwardRequest.FromString(self._native_body())
        message = pb2.ForwardBackwardRequest()
        message.CopyFrom(self.request)
        data = message.forward_backward_input.data
        for wire, _ in self._wires():
            data.add(data=_nested_to_bytes(wire))
        return message

    def serialize(self) -> bytearray:
        """Return the serialized request, writing each datum in place."""
        if self.native:
            return bytearray(self._native_body())
        head_bytes, static, tail_bytes = self.envelope()
        input_size = sum(self.datum_field_sizes) + len(static)
        buffer = bytearray(
            len(head_bytes) + _length_delimited_field_size(input_size) + len(tail_bytes)
        )
        view = memoryview(buffer)
        offset = len(head_bytes)
        view[:offset] = head_bytes
        view[offset] = _INPUT_FIELD_TAG
        offset = _put_varint(view, offset + 1, input_size)
        for wire, size in self._wires():
            view[offset] = _DATA_FIELD_TAG
            offset = _put_varint(view, offset + 1, _length_delimited_field_size(size))
            view[offset] = _DATA_FIELD_TAG
            offset = _put_varint(view, offset + 1, size)
            offset = _nested_write_into(view, offset, wire)
        for raw in (static, tail_bytes):
            view[offset : offset + len(raw)] = raw
            offset += len(raw)
        if offset != len(buffer):
            raise _data_changed()
        return buffer

    def _wire(self, sample: dict) -> dict:
        wire = _wire_datum(sample)
        if self.strip_routing:
            wire = {
                k: v for k, v in wire.items() if not k.startswith("expert_routing_")
            }
        return wire

    def _wires(self) -> Iterator[tuple[dict, int]]:
        """Yield each sample's wire value and payload size, as planned."""
        if len(self.data) != len(self.datum_field_sizes):
            raise _data_changed()
        for sample, planned in zip(self.data, self.datum_field_sizes, strict=True):
            wire = self._wire(sample)
            size = _nested_encoded_size(wire)
            if (
                _length_delimited_field_size(_length_delimited_field_size(size))
                != planned
            ):
                raise _data_changed()
            yield wire, size


def _sendable(
    piece: _ForwardBackwardPiece,
) -> pb2.ForwardBackwardRequest | _ForwardBackwardPiece:
    """Requests under the upload threshold go inline as one message."""
    return piece.message() if piece.size < _UPLOAD_THRESHOLD_BYTES else piece


def _merge_forward_backward_sub_batch_results(
    results: list[ForwardResult], chunk_sizes: list[int], *, custom: bool = False
) -> ForwardResult:
    """Restore the logical batch's result from sequential sub-batches.

    A custom loss (``custom``) reduces within each example and reports the
    sum over the request's examples as ``loss`` and its declared ``custom/``
    metrics, so those add across sub-batches.
    """
    if not results:
        raise RiverError("forward_backward sub-batch plan was empty")
    if len(results) == 1:
        return results[0]

    # A sub-batch result has server-finalized derived metrics and model-specific
    # state. Keep only values this client can combine exactly; reporting the
    # last chunk's value as a logical-batch metric is silently incorrect.
    metrics: dict[str, float] = {}
    for key in _FORWARD_BACKWARD_SUM_METRIC_KEYS:
        values = [result.metrics[key] for result in results if key in result.metrics]
        if values:
            metrics[key] = sum(values)
    for key in _FORWARD_BACKWARD_MAX_METRIC_KEYS:
        values = [result.metrics[key] for result in results if key in result.metrics]
        if values:
            metrics[key] = max(values)

    if custom:
        for key in {
            key
            for result in results
            for key in result.metrics
            if key == "loss" or key.startswith("custom/")
        }:
            metrics[key] = math.fsum(result.metrics.get(key, 0.0) for result in results)
    # The server reports a built-in loss as its sum-loss divided by the number
    # of valid datums. A failing datum fails the whole sub-request, so the
    # submitted datum count is the correct denominator for every result.
    elif all("loss" in result.metrics for result in results):
        total_items = sum(chunk_sizes)
        metrics["loss"] = (
            sum(
                result.metrics["loss"] * size
                for result, size in zip(results, chunk_sizes)
            )
            / total_items
        )
    if any("micro_batches" in result.metrics for result in results):
        metrics["micro_batches"] = sum(
            result.metrics.get("micro_batches", 0.0) for result in results
        )

    # Re-derive the public loss statistics from their raw numerator and
    # denominator fields, matching the server's cross-crew aggregation.
    _derive_metric_ratio(metrics, "loss_mean", "loss_sum", "weight_sum")
    for key in (
        "mean_ratio",
        "kl",
        "entropy",
        "clip_frac",
        "truncation_frac",
        "quad_penalty",
    ):
        numerator = {
            "mean_ratio": "ratio_sum",
            "kl": "log_ratio_sum",
            "entropy": "entropy_sum",
            "clip_frac": "clip_count",
            "truncation_frac": "trunc_count",
            "quad_penalty": "quad_penalty_sum",
        }[key]
        _derive_metric_ratio(metrics, key, numerator, "num_response")
    _derive_metric_ratio(metrics, "ref_kl_k3", "ref_kl_k3_sum", "kl_weight_sum")
    _derive_metric_ratio(
        metrics, "ref_kl_penalty", "ref_kl_penalty_sum", "kl_weight_sum"
    )
    _derive_metric_ratio(metrics, "echo_loss", "echo_loss_sum", "echo_weight_sum")
    _derive_metric_ratio(metrics, "echo_penalty", "echo_penalty_sum", "echo_weight_sum")
    _derive_metric_ratio(metrics, "ce_loss", "ce_loss_sum", "num_ce_tokens")
    _derive_metric_ratio(metrics, "opsd_kl", "kl_loss_sum", "num_kl_tokens")
    _derive_metric_ratio(
        metrics,
        "moe/expert_capping_ratio_avg",
        "moe/expert_capping_ratio_sum",
        "moe/expert_capping_layer_count",
    )
    _derive_metric_ratio(
        metrics,
        "moe/expert_capping_drop_fraction",
        "moe/expert_capping_dropped_pairs_sum",
        "moe/expert_capping_token_pairs_sum",
    )
    if (
        "moe/expert_capping_dropped_pairs_sum" not in metrics
        and metrics.get("moe/routing_expected_contributor_count", 0.0) > 0.0
        and metrics.get("moe/routing_contributor_count")
        == metrics.get("moe/routing_expected_contributor_count")
        and metrics.get("moe/dropless_routing_contributor_count")
        == metrics.get("moe/routing_expected_contributor_count")
    ):
        metrics["moe/dropless_routing"] = 1.0
        metrics["moe/expert_capping_drop_fraction"] = 0.0

    logprobs = None
    if all(result.logprobs is not None for result in results):
        logprobs = [item for result in results for item in result.logprobs or []]
    return ForwardResult(metrics=metrics, logprobs=logprobs)


def _derive_metric_ratio(
    metrics: dict[str, float], output: str, numerator: str, denominator: str
) -> None:
    if numerator in metrics and metrics.get(denominator, 0.0) > 0.0:
        metrics[output] = metrics[numerator] / metrics[denominator]
    else:
        metrics.pop(output, None)


_GRPC_CHANNEL_BASE_OPTIONS: list[tuple[str, object]] = [
    # Prefixes the wire user-agent (`river-client-python/x.y.z
    # grpc-python/...`), identifying the SDK even on paths that bypass
    # `_get_metadata`.
    ("grpc.primary_user_agent", _CLIENT_IDENTIFIER),
    ("grpc.keepalive_time_ms", 10_000),
    ("grpc.keepalive_timeout_ms", 5_000),
    ("grpc.keepalive_permit_without_calls", 1),
    ("grpc.http2.max_pings_without_data", 0),
    # Message-size limits so large training responses (per-token logprobs for
    # long sequences / big batches) don't hit gRPC's default 4 MiB cap.
    ("grpc.max_receive_message_length", _GRPC_MAX_MESSAGE_SIZE_BYTES),
    ("grpc.max_send_message_length", _GRPC_MAX_MESSAGE_SIZE_BYTES),
]


def _grpc_channel_options(
    *, enable_retries: bool, compression: Literal["gzip"] | None = None
) -> list[tuple[str, object]]:
    options = list(_GRPC_CHANNEL_BASE_OPTIONS)
    if compression == "gzip":
        # A channel option covers unary RPCs, streamed results, and every
        # dedicated upload connection. gRPC also decodes compressed responses.
        options.append(
            ("grpc.default_compression_algorithm", int(grpc.Compression.Gzip))
        )
    if enable_retries:
        options.extend(
            (
                ("grpc.service_config", _SERVICE_CONFIG),
                ("grpc.enable_retries", 1),
            )
        )
    else:
        options.append(("grpc.enable_retries", 0))
    return options


_GRPC_CHANNEL_OPTIONS = _grpc_channel_options(enable_retries=True)

_HEARTBEAT_INTERVAL_SECS = 2.0
# Per-call deadline for a single heartbeat RPC. Generous so that on a slow or
# congested network a heartbeat that *would* succeed (just with high latency)
# still completes and counts as a success, instead of being cut short and
# recorded as a DEADLINE_EXCEEDED failure. A healthy heartbeat returns in <100ms,
# so this only bounds the worst case and does not affect the 2s send cadence;
# it just lets an occasional good beat land and reset the liveness window even
# when the network is badly degraded.
_HEARTBEAT_RPC_TIMEOUT_SECS = 30.0
_HEARTBEAT_MAX_ATTEMPTS = 3
_HEARTBEAT_RETRY_BACKOFF_SECS = 0.5
# How long to tolerate heartbeat failures before deciding the session is dead.
# The background thread keeps beating (every _HEARTBEAT_INTERVAL_SECS) the whole
# time; these only govern when a *sustained* failure run makes us give up.
# Two separate thresholds:
#   - transport  : gRPC couldn't reach/serve the server in time (pod rolling,
#                  network blip, or the server briefly overloaded so heartbeats
#                  time out with DEADLINE_EXCEEDED). The request is still alive
#                  server-side, so keep trying for a long time — aligned with the
#                  server's session-active window (30 min), past which the server
#                  reaps the session anyway and retrying can't recover it.
#   - rejection  : server explicitly rejected the heartbeat (session truly gone
#                  from its DB / owner mismatch). Not recoverable by retrying, but
#                  we still grant a grace window to ride out a transient blip
#                  (e.g. failover / row replication lag) before erroring out.
_HEARTBEAT_UNHEALTHY_AFTER_SECS = 120.0
_HEARTBEAT_UNHEALTHY_AFTER_TRANSPORT_SECS = 1800.0

# Status codes that indicate a transient transport-layer failure where the
# request is likely still alive on the server and will succeed if we retry.
_TRANSIENT_GRPC_STATUS_CODES = frozenset({"UNAVAILABLE", "DEADLINE_EXCEEDED"})

# Backoff schedule for polling retries when we hit a transient gRPC error.
# Capped so we don't wait too long between polls, but backs off enough not
# to hammer a recovering server.
_POLL_RETRY_INITIAL_SLEEP_SECS = 0.5
_POLL_RETRY_MAX_SLEEP_SECS = 5.0

# Backoff schedule for Submit-RPC retries (the first call of every user-facing
# operation). Sits on top of gRPC's built-in retry policy so short transient
# transport outages don't fail the user's call before the operation even gets
# a ``request_id``. Bounded by the same window as the heartbeat transport
# tolerance (_HEARTBEAT_UNHEALTHY_AFTER_TRANSPORT_SECS) — past that point the
# server has reaped the session anyway, so retrying can't recover it.
_SUBMIT_RETRY_INITIAL_SLEEP_SECS = 1.0
_SUBMIT_RETRY_MAX_SLEEP_SECS = 8.0


# Parallel-chunk upload of large request bodies. A single gRPC message rides
# one TCP connection, so upload throughput is capped by the sender's kernel
# send buffer over one round trip (~3.3MB in flight on stock Linux — ~19MB/s
# at 170ms to the API edge). Bodies at or above the threshold are split into
# chunks and shipped over separate connections (CreateUpload / UploadChunk),
# then submitted as a thin request referencing the upload. The server
# assembles and processes the identical bytes, so semantics are unchanged.
_UPLOAD_THRESHOLD_BYTES = int(
    os.environ.get("RIVER_UPLOAD_THRESHOLD_BYTES", 64 * 1024 * 1024)
)
_REQUIRE_CHUNKED_UPLOAD = os.environ.get("RIVER_REQUIRE_CHUNKED_UPLOAD") == "1"
_UPLOAD_CHUNK_BYTES = int(os.environ.get("RIVER_UPLOAD_CHUNK_BYTES", 32 * 1024 * 1024))
_UPLOAD_PARALLELISM = int(os.environ.get("RIVER_UPLOAD_PARALLELISM", "6"))
# Requests may be submitted from several threads at once (an RL trainer's
# concurrent backward uploads): sequence ids and the upload pool are shared.
_SEQ_ID_LOCK = threading.Lock()
_UPLOAD_STUBS_LOCK = threading.Lock()
# Server-side cap on chunks per upload session; chunk size grows past
# _UPLOAD_CHUNK_BYTES rather than exceeding this.
_UPLOAD_MAX_CHUNKS = 16
_UPLOAD_CHUNK_RETRIES = 3
_UPLOAD_CHUNK_TIMEOUT_SECS = 120.0

_logger = logging.getLogger(__name__)

# Default timeout for client operations. Set to 1 day so jobs keep running
# while the backend recovers from transient issues rather than failing fast.
_DEFAULT_TIMEOUT_SECS = 86_400.0
_ABORT_TIMEOUT_SECS = 30.0
_SAMPLE_POLL_INTERVAL_SECS = 1.0
_STREAM_READ_TIMEOUT_SECS = 60.0


def _warn_return_logprobs_ignored(return_logprobs: bool) -> None:
    if return_logprobs:
        # Attribute to the first frame outside this package: a fixed
        # stacklevel can't cover both the direct submit call and the
        # sync wrapper's delegation, and the default filters only show
        # DeprecationWarning attributed to user code.
        warnings.warn(
            "return_logprobs is ignored for forward_backward; training "
            "logprobs are returned when the worker includes them in the result",
            DeprecationWarning,
            stacklevel=2,
            skip_file_prefixes=(os.path.dirname(os.path.abspath(__file__)),),
        )


def _require_ids_only_routing_replay(force_routing_replay: object) -> None:
    """Reject internal wire modes at the public client boundary."""
    if not isinstance(force_routing_replay, bool):
        raise TypeError("force_routing_replay must be a bool")


def _is_transient_connection_error(error: Exception) -> bool:
    """Return True when `error` is a transport-level gRPC failure that's safe
    to retry (the request is still in flight or queued server-side)."""
    return (
        isinstance(error, RiverConnectionError)
        and error.status_code in _TRANSIENT_GRPC_STATUS_CODES
    )


# gRPC status codes that are TERMINAL on the idempotent RetrieveFuture poll:
# retrying can't clear them (auth / identity / argument / state problems), so we
# surface them immediately rather than masking the real, actionable error.
#
# Everything NOT in this set is retried by default on the poll — including
# INTERNAL/UNKNOWN/ABORTED/RESOURCE_EXHAUSTED and the HTTP/2 stream resets
# (RST_STREAM / GOAWAY / connection reset) that an external L7 LB throws on
# long-lived / large-response streams. The poll is an idempotent read, so
# re-polling is side-effect-free; we only need to fail fast on the unrecoverable
# codes, not enumerate every transient one.
_POLL_TERMINAL_STATUS_CODES = frozenset(
    {
        "UNAUTHENTICATED",
        "PERMISSION_DENIED",
        "NOT_FOUND",
        "INVALID_ARGUMENT",
        "FAILED_PRECONDITION",
        "ALREADY_EXISTS",
        "UNIMPLEMENTED",
        "CANCELLED",
    }
)
# Max default (non-in-flight) retries per poll before giving up, counted since
# the last successful poll — NOT strictly back-to-back. An interleaved
# UNAVAILABLE/DEADLINE_EXCEEDED takes the in-flight retry path and does NOT reset
# the counter, so a run like INTERNAL, UNAVAILABLE, INTERNAL, … still trips the
# cap. That's deliberate: it bounds a deterministically-failing response (e.g.
# one too large for the LB, which resets every attempt) so it surfaces instead
# of hanging until the operation timeout, even when the server is also
# intermittently UNAVAILABLE. UNAVAILABLE/DEADLINE_EXCEEDED are exempt from the
# count — the request is still in flight server-side — and retried until the
# timeout. The counter resets only on a successful poll (including
# ``try_again``).
_POLL_MAX_RETRIES = 6


def _result_top_logprobs(result, field: str) -> TopLogprobs | None:
    if not result.HasField(field):
        return None
    block = getattr(result, field)
    return TopLogprobs._from_packed(
        block.token_ids, block.logprobs, (block.rows, block.width)
    )


def _optional_proto_list(message, field_name: str) -> list:
    """Return a proto repeated field as a list when this client/server pair has it.

    River services may roll independently from the Python client. Keep additive
    response fields optional so mixed-version deployments can still serve basic
    generation.
    """
    return list(getattr(message, field_name, []) or [])


def _expert_routing_proto_to_dict(er) -> dict | None:
    """Convert an ``ExpertRouting`` proto submessage into a plain dict
    for downstream consumers, or ``None`` when the message is unset or
    empty.

    Output shape mirrors the ``ExpertRouting`` dataclass:

      * ``num_tokens`` (int) — informational; equals ``seqlen - 1``.
      * ``num_decoder_layers`` (int) — informational.
      * ``top_k`` (int) — informational.
      * ``layer_indices`` (list[int]) — informational.
      * ``topk_ids`` (bytes, int16 LE) — authoritative.

    Routing replay is ids-only. Any captured weights are ignored because the
    trainer recomputes weights with its live gate at the captured experts.
    """
    if er is None:
        return None
    ids = getattr(er, "topk_ids", b"") or b""
    handle = getattr(er, "routing_handle", "") or ""
    if not ids and not handle:
        return None
    result = {
        "num_tokens": int(getattr(er, "num_tokens", 0)),
        "num_decoder_layers": int(getattr(er, "num_decoder_layers", 0)),
        "top_k": int(getattr(er, "top_k", 0)),
        "layer_indices": list(getattr(er, "layer_indices", []) or []),
        "topk_ids": bytes(ids),
        "handle": handle,
    }
    # Chunk fields appear only on a chunk; an API replica that predates them
    # drops them, and the reply then reads as a capture without a start.
    try:
        chunked = er.HasField("chunk_start")
    except (AttributeError, ValueError):
        chunked = False
    if chunked:
        result["chunk_start"] = int(er.chunk_start)
    cached_rows = int(getattr(er, "cached_rows", 0) or 0)
    if cached_rows:
        result["cached_rows"] = cached_rows
    return result


def _tokens_and_logprobs_from_raw(
    r: dict,
    tokenizer,
    max_tokens: int,
) -> tuple[list[int], list[float], str]:
    """Resolve generated token IDs, logprobs, and stop reason from a raw result.

    Prefers server-side ``token_ids`` when populated (native /generate path).
    Falls back to ``tokenizer.encode(text)`` when they are absent (legacy
    worker or OpenAI fallback). Aligns ``token_logprobs`` with the resolved
    tokens, padding with 0.0 if needed.
    """
    text = r["text"]
    server_token_ids: list[int] = r.get("token_ids") or []
    token_logprobs: list[float] = r.get("token_logprobs", [])
    if server_token_ids:
        tokens = list(server_token_ids)
    else:
        tokens = tokenizer.encode(text, add_special_tokens=False)

    if token_logprobs and len(token_logprobs) == len(tokens):
        logprobs = list(token_logprobs)
    elif token_logprobs:
        logprobs = list(token_logprobs[: len(tokens)])
        while len(logprobs) < len(tokens):
            logprobs.append(0.0)
    else:
        logprobs = [0.0] * len(tokens)

    stop_reason = "length" if len(tokens) >= max_tokens else "stop"
    return tokens, logprobs, stop_reason


def _optional_prompt_logprobs(
    r: dict, return_prompt_logprobs: bool
) -> list[float] | None:
    if not return_prompt_logprobs:
        return None
    return list(r.get("prompt_token_logprobs", []) or [])


def _optional_sampling_log_masses(
    r: dict, return_sampling_log_mass: bool
) -> np.ndarray | None:
    """Return requested log masses, one per output token logprob.

    A server that predates the field drops the request flag and returns none,
    which must not reach callers as a silently absent sampled distribution.
    """
    if not return_sampling_log_mass:
        return None
    masses = np.array(r["sampling_log_masses"], dtype=np.float64)
    tokens = len(r.get("token_logprobs") or [])
    if len(masses) != tokens:
        raise RiverError(
            f"return_sampling_log_mass was requested, but the server returned "
            f"{len(masses)} sampling log masses for {tokens} output tokens; the "
            "River API server or inference backend does not support it yet"
        )
    masses.flags.writeable = False
    return masses


def _optional_prompt_token_ids(
    r: dict, return_prompt_token_ids: bool
) -> list[int] | None:
    """Return server-provided prompt token IDs when they were requested."""
    if not return_prompt_token_ids:
        return None
    ids = r.get("prompt_token_ids") or []
    return list(ids) if ids else None


def _routing_prompt_token_ids(
    prompt_dicts: list[dict], return_expert_routing: bool
) -> list[list[int] | np.ndarray | None] | None:
    """Submitted prompt IDs that routing samples report without a server echo.

    The server echoes prompt IDs only when asked (``return_prompt_token_ids``
    or ``return_prompt_logprobs``). A token-form prompt without images ran
    exactly the submitted IDs, so routing samples report those and keep
    ``Sample.prompt_token_ids`` aligned with ``expert_routing``. Text prompts
    and image prompts (whose placeholders the backend expands) have no local
    copy; callers that need the server's IDs request the echo.
    """
    if not return_expert_routing:
        return None
    return [None if d.get("images") else d.get("input_ids") for d in prompt_dicts]


# Where a sampling request starts storing routing rows: None stores the whole
# sequence, "generated" the rows of the generated tokens, an integer the rows
# from that position on.
RoutingStart = int | Literal["generated"] | None


def _normalize_routing_starts(
    routing_start: RoutingStart | Sequence[RoutingStart],
    num_prompts: int,
    return_expert_routing: bool,
) -> list[RoutingStart] | None:
    """One ``routing_start`` per prompt, or None when no prompt sets one."""
    if routing_start is None:
        return None
    if isinstance(routing_start, (list, tuple)):
        starts = list(routing_start)
        if len(starts) != num_prompts:
            raise ValueError(
                "`routing_start` must be one value or one value per prompt "
                f"({num_prompts} expected, got {len(starts)})"
            )
    else:
        starts = [routing_start] * num_prompts
    for index, start in enumerate(starts):
        if start is None or (isinstance(start, str) and start == "generated"):
            continue
        if isinstance(start, bool) or not isinstance(start, (int, np.integer)):
            raise TypeError(
                '`routing_start` must be None, "generated" or a nonnegative integer'
            )
        if start < 0:
            raise ValueError("`routing_start` must not be negative")
        starts[index] = int(start)
    if all(start is None for start in starts):
        return None
    if not return_expert_routing:
        raise ValueError("`routing_start` requires return_expert_routing=True")
    return starts


_MAX_ROUTING_KEY_BYTES = 256


def _normalize_routing_keys(
    routing_key: str | Sequence[str | None] | None,
    num_prompts: int,
) -> list[str | None] | None:
    """One optional advisory routing key per prompt, or None when unset."""
    if routing_key is None:
        return None
    if isinstance(routing_key, str):
        keys: list[str | None] = [routing_key] * num_prompts
    elif isinstance(routing_key, (list, tuple)):
        keys = list(routing_key)
        if len(keys) != num_prompts:
            raise ValueError(
                "`routing_key` must be one value or one value per prompt "
                f"({num_prompts} expected, got {len(keys)})"
            )
    else:
        raise TypeError(
            "`routing_key` must be None, a string, or a sequence of strings"
        )
    for index, key in enumerate(keys):
        if key is None or key == "":
            keys[index] = None
            continue
        if not isinstance(key, str):
            raise TypeError("`routing_key` entries must be strings or None")
        encoded = key.encode("utf-8")
        if len(encoded) > _MAX_ROUTING_KEY_BYTES:
            raise ValueError(
                f"`routing_key` too long: {len(encoded)} bytes "
                f"(max {_MAX_ROUTING_KEY_BYTES})"
            )
        if not all(0x21 <= b <= 0x7E for b in encoded):
            raise ValueError(
                "`routing_key` must contain only visible ASCII characters (0x21..=0x7e)"
            )
    if all(key is None for key in keys):
        return None
    return keys


def _routing_starts(prompt_dicts: list[dict]) -> list[RoutingStart] | None:
    """Each prompt's ``routing_start``, or None when no prompt sets one."""
    if not any("routing_start" in prompt for prompt in prompt_dicts):
        return None
    return [prompt.get("routing_start") for prompt in prompt_dicts]


def _model_features(capabilities: ServerCapabilities, model: str) -> frozenset[str]:
    """The features ``capabilities`` lists for ``model``."""
    features = capabilities.model_features.get(model)
    if features is None and len(capabilities.model_features) == 1:
        # The server may answer with the canonical name of an alias.
        (features,) = capabilities.model_features.values()
    return features or frozenset()


def _normalize_per_prompt_images(
    prompts: list[str],
    images: list[Image] | list[list[Image]] | None,
) -> list[list[Image]]:
    """Coerce ``images`` to per-prompt list-of-lists shape.

    Three accepted forms:

    * ``None`` → empty image list per prompt (text-only).
    * ``list[Image]`` (flat) → applies to every prompt (i.e. broadcast
      the same image set to all prompts in the batch). Useful when
      sending a single prompt with a single image.
    * ``list[list[Image]]`` (nested) → per-prompt explicit; outer
      length must match ``len(prompts)``.

    Raises ``ValueError`` on mismatched lengths or wrong types.
    """
    if images is None:
        return [[] for _ in prompts]
    if not isinstance(images, list):
        raise ValueError(f"images must be a list, got {type(images).__name__}")
    if len(images) == 0:
        return [[] for _ in prompts]

    def normalize(image):
        if isinstance(image, ImageHandle):
            return image
        if isinstance(image, (bytes, bytearray, memoryview)):
            return bytes(image)
        raise ValueError("images entries must be bytes or ImageHandle")

    if isinstance(images[0], list):
        if len(images) != len(prompts):
            raise ValueError("images length does not match prompts length")
        if not all(isinstance(part, list) for part in images):
            raise ValueError("per-prompt images must all be lists")
        return [[normalize(image) for image in part] for part in images]
    flat = [normalize(image) for image in images]
    return [list(flat) for _ in prompts]


def _check_token_array(ids: np.ndarray, name: str) -> None:
    """Reject a token id array that is not one-dimensional non-negative ints."""
    if ids.ndim != 1 or ids.dtype.kind not in "iu":
        raise ValueError(f"{name} must contain only ints, got {ids.dtype} array")
    if ids.size and ids.min() < 0:
        raise ValueError(f"{name} contains negative token id {ids.min()}")


def _normalize_prompt_token_ids(
    prompt_token_ids: list[int] | list[list[int]] | np.ndarray | list[np.ndarray],
    *,
    validated: bool = False,
) -> list[list[int] | np.ndarray]:
    """Normalize ``prompt_token_ids`` to per-prompt form.

    A flat ``list[int]`` (or one-dimensional integer array) means a single
    token prompt. A prompt given as an integer array stays an array: RL
    contexts are tens of thousands of ids, which as a Python list cost eight
    times their int32 bytes. Rejects empty prompts and non-int ids early — an
    empty or malformed id list on the wire is at best a confusing server error
    and at worst (on older servers) a crashed sampler. ``validated`` ids, as
    lowered from ``model_input`` chunks, are known to be non-negative ints and
    are only checked for emptiness; the per-id checks walk every token of
    every multi-turn prompt otherwise.
    """
    if prompt_token_ids is None or len(prompt_token_ids) == 0:
        raise ValueError("prompt_token_ids must not be empty")

    # Like lists, a caller's arrays are copied: results report the ids
    # submitted even if the caller reuses its buffer before they arrive.
    # Validated ids were lowered into new arrays already.
    def own(ids):
        if isinstance(ids, np.ndarray):
            return ids if validated else np.array(ids)
        return list(ids)

    per_prompt: list[list[int] | np.ndarray]
    if isinstance(prompt_token_ids, np.ndarray) and prompt_token_ids.ndim == 1:
        per_prompt = [own(prompt_token_ids)]
    elif isinstance(prompt_token_ids[0], (list, tuple, np.ndarray)):
        per_prompt = [own(ids) for ids in prompt_token_ids]
    else:
        per_prompt = [list(prompt_token_ids)]  # type: ignore[arg-type]
    for idx, ids in enumerate(per_prompt):
        if len(ids) == 0:
            raise ValueError(f"prompt_token_ids[{idx}] must not be empty")
        if isinstance(ids, np.ndarray):
            if not validated:
                _check_token_array(ids, f"prompt_token_ids[{idx}]")
            continue
        if validated:
            continue
        # A list of non-negative ints, the usual case and tens of thousands
        # of ids long on multi-turn prompts, passes in two C-speed sweeps;
        # anything else takes the element-wise checks for their diagnostics.
        if set(map(type, ids)) == {int} and min(ids) >= 0:
            continue
        for token_id in ids:
            if not isinstance(token_id, int) or isinstance(token_id, bool):
                raise ValueError(
                    f"prompt_token_ids[{idx}] must contain only ints, got "
                    f"{type(token_id).__name__}"
                )
            if token_id < 0:
                raise ValueError(
                    f"prompt_token_ids[{idx}] contains negative token id {token_id}"
                )
    return per_prompt


# Placeholder token strings per multimodal family (mirrors Qwen image_pad,
# Kimi media_pad, GLM image, DeepSeek V4.1 image, Nemotron <image>, Muse Spark
# <|patch|>, and Mistral 5 / Pixtral [IMG]; duplicated here to keep client.py
# free of renderer imports). ``_lower_model_input_chunks`` resolves them
# through the caller's tokenizer — a given vocabulary exposes exactly one of
# these.
_IMAGE_PAD_TOKEN_CANDIDATES = (
    "<|image_pad|>",
    "<|media_pad|>",
    "<|image|>",
    "<｜deepseek_image｜>",
    "<image>",
    "<|patch|>",
    "[IMG]",
)


def _image_placeholder_token_id(tokenizer: Any) -> int:
    """Resolve the model's image placeholder token id via its tokenizer."""
    unk_id = getattr(tokenizer, "unk_token_id", None)
    for token in _IMAGE_PAD_TOKEN_CANDIDATES:
        try:
            token_id = tokenizer.convert_tokens_to_ids(token)
        except (KeyError, ValueError):
            # TikToken-backed tokenizers (Kimi) raise on unknown tokens
            # instead of returning the unk id.
            continue
        if (
            token_id is None
            or token_id < 0
            or (unk_id is not None and token_id == unk_id)
        ):
            continue
        return int(token_id)
    raise ValueError(
        f"tokenizer has none of {_IMAGE_PAD_TOKEN_CANDIDATES!r}; "
        "`model_input` image chunks require a multimodal base model"
    )


def _lower_model_input_chunks(
    model_input: list[dict] | list[list[dict]],
    *,
    image_placeholder_token_id: int,
) -> tuple[list[list[int] | np.ndarray], list[list[Image]]]:
    """Lower training-style ``model_input`` chunk lists to the token-form
    sampling representation.

    Accepts one prompt (``list[chunk]``) or a batch (``list[list[chunk]]``),
    where chunks follow the training-datum convention
    (:meth:`Session._encode_chunked_datum`): ``{"type": "text", "tokens":
    [...]}`` and ``{"type": "image", "data": bytes, ...}``, with any
    vision start/end marker tokens living in the neighboring text chunks.

    Per prompt, text chunks concatenate verbatim and each image chunk
    becomes exactly ONE un-expanded placeholder token — the inference
    backend re-expands it server-side from the image bytes — with the
    bytes collected in chunk order. This means the placeholder count
    always matches the image count by construction, and the identical
    ``model_input`` list works for both ``sample()`` and
    ``forward_backward()``.

    ``expected_tokens`` and ``format`` on image chunks are accepted and
    ignored (the backend derives the true expansion from the bytes;
    format is sniffed from the magic header). To validate that the
    backend's expansion matches a training-side ``expected_tokens``,
    sample with ``return_prompt_logprobs=True``: the echoed
    ``Sample.prompt_token_ids`` has the expanded length, so the total
    image expansion is ``len(prompt_token_ids) - sum(text chunk
    lengths)``. (Expanded image positions echo as internal pad ids —
    typically 0 — not as the placeholder token id.)

    Text chunk tokens may be integer arrays, as trajectories store them. A
    prompt whose text chunks are all integer arrays lowers to one int array
    instead of a list, so long contexts never become Python ints; the ids
    are the same. Any other prompt lowers to a list of plain ints.
    """
    if not isinstance(model_input, list) or not model_input:
        raise ValueError("model_input must be a non-empty list")
    per_prompt_chunks: list[list[dict]]
    if isinstance(model_input[0], dict):
        per_prompt_chunks = [model_input]  # type: ignore[list-item]
    else:
        per_prompt_chunks = [list(chunks) for chunks in model_input]  # type: ignore[arg-type]

    prompt_token_ids: list[list[int] | np.ndarray] = []
    per_prompt_images: list[list[Image]] = []
    for pidx, chunks in enumerate(per_prompt_chunks):
        parts: list[list[int] | np.ndarray] = []
        images: list[Image] = []
        text_lists = False
        for cidx, chunk in enumerate(chunks):
            if not isinstance(chunk, dict) or "type" not in chunk:
                raise ValueError(
                    f"model_input[{pidx}][{cidx}] must be a dict with a 'type' "
                    f"field; got {chunk!r}"
                )
            ctype = chunk["type"]
            if ctype == "text":
                tokens = chunk.get("tokens")
                if tokens is None:
                    raise ValueError(
                        f"model_input[{pidx}][{cidx}]: text chunk missing 'tokens'"
                    )
                if isinstance(tokens, np.ndarray) and tokens.dtype.kind in "iu":
                    _check_token_array(
                        tokens, f"model_input[{pidx}][{cidx}]: text chunk 'tokens'"
                    )
                    if tokens.dtype.kind == "u":
                        # Unsigned and signed ids would concatenate to floats.
                        if tokens.size and tokens.max() > np.iinfo(np.int64).max:
                            raise ValueError(
                                f"model_input[{pidx}][{cidx}]: text chunk 'tokens' "
                                "contains a token id out of range"
                            )
                        tokens = tokens.astype(np.int64)
                    parts.append(tokens)
                    continue
                # List chunks can be tens of thousands of ids on long
                # contexts too, so they are checked in C sweeps
                # rather than element by element: a list of plain ints is
                # taken as it is, anything else is coerced the way int()
                # always has been, and the smallest value rules out negatives.
                if not isinstance(tokens, list) or set(map(type, tokens)) != {int}:
                    try:
                        tokens = [int(t) for t in tokens]
                    except (TypeError, ValueError) as error:
                        raise ValueError(
                            f"model_input[{pidx}][{cidx}]: text chunk 'tokens' "
                            "must contain only ints"
                        ) from error
                if tokens and min(tokens) < 0:
                    raise ValueError(
                        f"model_input[{pidx}][{cidx}]: text chunk 'tokens' "
                        f"contains negative token id {min(tokens)}"
                    )
                parts.append(tokens)
                text_lists = True
            elif ctype == "image":
                data = chunk.get("data")
                if isinstance(data, ImageHandle):
                    data_bytes = data
                elif isinstance(data, (bytes, bytearray, memoryview)):
                    data_bytes = bytes(data)
                elif isinstance(data, np.ndarray) and data.dtype == np.uint8:
                    data_bytes = data.tobytes()
                else:
                    raise ValueError(
                        f"model_input[{pidx}][{cidx}]: image chunk 'data' must "
                        f"be bytes or uint8 ndarray; got {type(data)!r}"
                    )
                parts.append([image_placeholder_token_id])
                images.append(data_bytes)
            else:
                raise ValueError(
                    f"model_input[{pidx}][{cidx}] has unsupported type {ctype!r} "
                    "(expected 'text' or 'image')"
                )
        ids: list[int] | np.ndarray
        if not text_lists and any(isinstance(part, np.ndarray) for part in parts):
            # The only list parts left are image placeholders.
            ids = np.concatenate(
                [
                    part
                    if isinstance(part, np.ndarray)
                    else np.asarray(
                        part,
                        dtype=np.int32
                        if 0 <= image_placeholder_token_id <= np.iinfo(np.int32).max
                        else np.int64,
                    )
                    for part in parts
                ]
            )
            n_placeholders = int(np.count_nonzero(ids == image_placeholder_token_id))
        else:
            ids = [
                token
                for part in parts
                for token in (part.tolist() if isinstance(part, np.ndarray) else part)
            ]
            n_placeholders = ids.count(image_placeholder_token_id)
        # The lowering emits exactly one placeholder per image chunk, so any
        # surplus means a placeholder id was hand-written into a text chunk.
        # The backend cannot recover from that (placeholders > images fails
        # deep in the engine and gets retried as if transient; images >
        # placeholders silently drops images), so reject it here where the
        # placeholder id is known.
        if n_placeholders != len(images):
            raise ValueError(
                f"model_input[{pidx}]: found {n_placeholders} image placeholder "
                f"token(s) (id {image_placeholder_token_id}) for {len(images)} "
                "image chunk(s). Do not put placeholder ids inside text chunks; "
                "each image chunk supplies its own placeholder."
            )
        prompt_token_ids.append(ids)
        per_prompt_images.append(images)
    return prompt_token_ids, per_prompt_images


def _resolve_model_input(
    model_input: list[dict] | list[list[dict]] | None,
    *,
    prompts: str | list[str] | None,
    prompt_token_ids: list[int] | list[list[int]] | None,
    images: list[Image] | list[list[Image]] | None,
    tokenizer: Any,
) -> tuple[
    str | list[str] | None,
    list[int] | list[list[int] | np.ndarray] | None,
    list[Image] | list[list[Image]] | None,
]:
    """Fold an optional ``model_input`` into ``(prompts, prompt_token_ids,
    images)``. No-op when ``model_input`` is None."""
    if model_input is None:
        return prompts, prompt_token_ids, images
    if prompts is not None or prompt_token_ids is not None or images is not None:
        raise ValueError(
            "model_input is mutually exclusive with prompts, prompt_token_ids, "
            "and images"
        )
    # Resolve the image placeholder only when an image chunk is present: a
    # text-only model (e.g. Nemotron) has no such token, and every RL prompt
    # goes through model_input whether or not it carries images.
    chunk_lists = (
        [model_input]
        if model_input and isinstance(model_input[0], dict)
        else model_input
    )
    has_image_chunks = any(
        isinstance(chunk, dict) and chunk.get("type") == "image"
        for chunks in chunk_lists
        for chunk in (chunks if isinstance(chunks, list) else [])
    )
    lowered_ids, lowered_images = _lower_model_input_chunks(
        model_input,
        image_placeholder_token_id=(
            _image_placeholder_token_id(tokenizer) if has_image_chunks else -1
        ),
    )
    has_images = any(imgs for imgs in lowered_images)
    return None, lowered_ids, (lowered_images if has_images else None)


def _build_sample_prompt_dicts(
    prompts: str | list[str] | None,
    *,
    num_samples: int,
    max_tokens: int,
    temperature: float,
    top_p: float,
    top_k: int,
    stop: list[str] | None,
    seed: int | None,
    return_prompt_logprobs: bool,
    logprobs: int | None,
    return_sampling_log_mass: bool = False,
    seeds: list[int] | None = None,
    images: list[Image] | list[list[Image]] | None = None,
    return_expert_routing: bool = False,
    prompt_token_ids: list[int] | list[list[int]] | None = None,
    prompt_token_ids_validated: bool = False,
    return_prompt_token_ids: bool = False,
    routing_start: RoutingStart | Sequence[RoutingStart] = None,
    routing_key: str | Sequence[str | None] | None = None,
) -> tuple[list[str] | list[list[int]], list[dict]]:
    if (prompts is None) == (prompt_token_ids is None):
        raise ValueError("exactly one of `prompts` and `prompt_token_ids` is required")

    token_prompts: list[list[int] | np.ndarray] | None = None
    if prompt_token_ids is not None:
        token_prompts = _normalize_prompt_token_ids(
            prompt_token_ids, validated=prompt_token_ids_validated
        )
        prompts = [""] * len(token_prompts)
    elif isinstance(prompts, str):
        prompts = [prompts]
    assert prompts is not None

    per_prompt_images = _normalize_per_prompt_images(prompts, images)
    routing_starts = _normalize_routing_starts(
        routing_start, len(prompts), return_expert_routing
    )
    routing_keys = _normalize_routing_keys(routing_key, len(prompts))
    sample_count = len(prompts) * num_samples
    if seed is not None and seeds is not None:
        raise ValueError("`seed` and `seeds` are mutually exclusive")
    if seeds is not None:
        if len(seeds) != sample_count:
            raise ValueError(
                "`seeds` must provide exactly one seed per prompt/sample "
                f"({sample_count} expected, got {len(seeds)})"
            )
        if any(
            not isinstance(value, int) or isinstance(value, bool) for value in seeds
        ):
            raise TypeError("`seeds` must contain integers")

    prompt_dicts: list[dict] = []
    for prompt_idx, prompt in enumerate(prompts):
        for sample_idx in range(num_samples):
            d: dict = {
                "prompt": prompt,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "top_p": top_p,
                "top_k": top_k,
            }
            if token_prompts is not None:
                d["input_ids"] = token_prompts[prompt_idx]
            if stop:
                d["stop"] = stop
            seed_index = prompt_idx * num_samples + sample_idx
            if seeds is not None:
                d["seed"] = seeds[seed_index]
            elif seed is not None:
                d["seed"] = seed + seed_index
            if return_prompt_logprobs:
                d["return_prompt_logprobs"] = True
            if return_prompt_token_ids:
                d["return_prompt_token_ids"] = True
            if logprobs is not None and logprobs > 0:
                d["logprobs"] = logprobs
            if return_expert_routing:
                d["return_expert_routing"] = True
            if routing_starts is not None and routing_starts[prompt_idx] is not None:
                d["routing_start"] = routing_starts[prompt_idx]
            if routing_keys is not None and routing_keys[prompt_idx] is not None:
                d["routing_key"] = routing_keys[prompt_idx]
            if return_sampling_log_mass:
                d["return_sampling_log_mass"] = True
            # All ``num_samples`` repeats of a prompt see the same
            # images — image processing is deterministic per image, no
            # per-sample variation.
            if per_prompt_images[prompt_idx]:
                d["images"] = list(per_prompt_images[prompt_idx])
            prompt_dicts.append(d)

    return (token_prompts if token_prompts is not None else prompts), prompt_dicts


def _group_sample_dicts(
    raw_results: list[dict],
    *,
    num_prompts: int,
    num_samples: int,
    tokenizer,
    max_tokens: int,
    model_step: int,
    request_id: str,
    return_prompt_logprobs: bool,
    return_prompt_token_ids: bool,
    return_sampling_log_mass: bool = False,
    submitted_prompt_token_ids: list[list[int] | np.ndarray | None] | None = None,
    routing_starts: list[RoutingStart] | None = None,
) -> list[list[Sample]]:
    expected = num_prompts * num_samples
    if len(raw_results) != expected:
        raise RiverError(
            f"Inference returned {len(raw_results)} results, "
            f"expected {expected} ({num_prompts} prompts x {num_samples} samples). "
            "This is a server-side bug."
        )

    grouped: list[list[Sample]] = []
    idx = 0
    for _prompt_idx in range(num_prompts):
        samples: list[Sample] = []
        for _sample_idx in range(num_samples):
            r = raw_results[idx]
            routing_start = None if routing_starts is None else routing_starts[idx]
            prompt_ids = _optional_prompt_token_ids(r, return_prompt_token_ids)
            if prompt_ids is None and submitted_prompt_token_ids is not None:
                submitted = submitted_prompt_token_ids[idx]
                if submitted is not None and len(submitted):
                    prompt_ids = (
                        submitted.tolist()
                        if isinstance(submitted, np.ndarray)
                        else list(submitted)
                    )
            idx += 1

            tokens, token_lps, stop_reason = _tokens_and_logprobs_from_raw(
                r, tokenizer, max_tokens
            )
            samples.append(
                Sample(
                    tokens=tokens,
                    text=r["text"],
                    logprobs=token_lps,
                    token_data_is_exact=bool(r.get("token_ids"))
                    and len(r.get("token_logprobs") or []) == len(r["token_ids"]),
                    stop_reason=stop_reason,
                    model_step=model_step,
                    policy_version=r.get("policy_version"),
                    policy_spans=r.get("policy_spans", []),
                    retained_kv=r.get("retained_kv", False),
                    kv_cache_policy_version=r.get("kv_cache_policy_version"),
                    cached_prompt_tokens=r.get("cached_prompt_tokens", 0),
                    prompt_tokens=r.get("prompt_tokens", 0),
                    prompt_logprobs=_optional_prompt_logprobs(
                        r, return_prompt_logprobs
                    ),
                    request_id=request_id,
                    prompt_token_ids=prompt_ids,
                    top_logprobs=r.get("top_logprobs"),
                    prompt_top_logprobs=r.get("prompt_top_logprobs"),
                    sampling_log_masses=_optional_sampling_log_masses(
                        r, return_sampling_log_mass
                    ),
                    expert_routing=_restore_chunk_start(
                        _dict_to_expert_routing(r.get("expert_routing")),
                        routing_start,
                        r.get("prompt_tokens", 0),
                        len(tokens),
                    ),
                    metrics=dict(r.get("metrics") or {}),
                )
            )
        grouped.append(samples)
    return grouped


def _dict_to_expert_routing(d: dict | None) -> ExpertRouting | None:
    """Materialize an ``ExpertRouting`` dataclass from the raw parsed dict
    produced by :meth:`Session._inference_to_dicts`. Returns ``None`` when
    the field was empty or absent on the wire."""
    if d is None:
        return None
    return ExpertRouting(
        topk_ids=bytes(d.get("topk_ids", b"") or b""),
        num_tokens=int(d.get("num_tokens", 0)),
        num_decoder_layers=int(d.get("num_decoder_layers", 0)),
        top_k=int(d.get("top_k", 0)),
        layer_indices=list(d.get("layer_indices", []) or []),
        handle=str(d.get("handle", "") or ""),
        chunk_start=(None if d.get("chunk_start") is None else int(d["chunk_start"])),
        cached_rows=int(d.get("cached_rows", 0) or 0),
    )


def _json_error_message(body: bytes) -> str | None:
    try:
        parsed = _json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, _json.JSONDecodeError):
        return None
    if not isinstance(parsed, dict):
        return None
    details = parsed.get("error", parsed)
    if isinstance(details, dict):
        message = details.get("message")
        code = details.get("code")
        if message and code:
            return f"{code}: {message}"
        if message:
            return str(message)
        if code:
            return str(code)
    return None


def _http_error(
    status_code: int,
    body: bytes,
    context: str,
) -> RiverError:
    message = _json_error_message(body) or f"{context} failed with HTTP {status_code}"
    if status_code in (401, 403):
        return AuthenticationError(message)
    if status_code == 404:
        return ModelNotFoundError(message)
    if status_code >= 500:
        return RiverConnectionError(
            message,
            status_code=str(status_code),
            details=message,
        )
    return RiverError(message)


def _http_exchange(
    request: _UrlRequest, timeout: float
) -> tuple[int | None, Any, bytes]:
    """Send ``request``: its HTTP error code (None on success), the error's
    headers, and the body."""
    try:
        opener = _env_overrides.river_proxy_opener()
        send = _urlopen if opener is None else opener.open
        with send(request, timeout=timeout) as response:
            return None, None, response.read()
    except HTTPError as error:
        with error:
            return error.code, error.headers, error.read()


def _http_exchange_by(
    request: _UrlRequest, timeout: float, deadline: float | None
) -> tuple[int | None, Any, bytes]:
    """``_http_exchange``, finished by ``deadline`` (a ``time.monotonic()``
    value) when one is given.

    A socket timeout bounds each blocking read, not the whole exchange, so the
    exchange runs on a thread the caller stops waiting for at the deadline;
    the thread ends at its socket timeout.
    """
    if deadline is None:
        return _http_exchange(request, timeout)
    outcome: concurrent.futures.Future = concurrent.futures.Future()

    def run() -> None:
        try:
            outcome.set_result(_http_exchange(request, timeout))
        except BaseException as error:
            outcome.set_exception(error)

    threading.Thread(target=run, name="river-rest", daemon=True).start()
    remaining = max(0.0, deadline - time.monotonic())
    # A socket timeout inside the exchange is also a TimeoutError: only an
    # unfinished exchange means the deadline passed.
    done, _ = concurrent.futures.wait([outcome], timeout=remaining)
    if outcome not in done:
        raise RiverTimeoutError(f"{request.full_url} timed out")
    return outcome.result()


def _scheduling_priority(value: int | None) -> int | None:
    if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
        raise TypeError("scheduling_priority must be an int or None")
    return value


def _http_base_url(endpoint: str, port: int, use_ssl: bool) -> str:
    scheme = "https" if use_ssl else "http"
    default_port = 443 if use_ssl else 80
    if port == default_port:
        return f"{scheme}://{endpoint}"
    return f"{scheme}://{endpoint}:{port}"


def _required_str_field(raw: dict[str, Any], field: str) -> str:
    value = raw.get(field)
    if not isinstance(value, str) or not value:
        raise RiverConnectionError(
            f"Deployment response missing string field {field!r}"
        )
    return value


def _optional_str_field(raw: dict[str, Any], field: str) -> str | None:
    value = raw.get(field)
    if value is None:
        return None
    if not isinstance(value, str):
        raise RiverConnectionError(
            f"Deployment response has non-string field {field!r}"
        )
    return value


def _deployment_from_raw(raw: dict[str, Any]) -> Deployment:
    replicas_raw = raw.get("replicas")
    if not isinstance(replicas_raw, dict):
        raise RiverConnectionError(
            "Deployment response missing object field 'replicas'"
        )
    replicas: dict[str, DeploymentReplicas] = {}
    for role, counts in replicas_raw.items():
        if not isinstance(counts, dict):
            raise RiverConnectionError(
                f"Deployment response has non-object replicas entry {role!r}"
            )
        replicas[str(role)] = DeploymentReplicas(
            desired=int(counts.get("desired", 0)),
            allocated=int(counts.get("allocated", 0)),
            ready=int(counts.get("ready", 0)),
            pending=int(counts.get("pending", 0)),
        )
    return Deployment(
        id=_required_str_field(raw, "id"),
        model=_required_str_field(raw, "model"),
        base_url=_required_str_field(raw, "base_url"),
        checkpoint=_required_str_field(raw, "checkpoint"),
        base_model=_required_str_field(raw, "base_model"),
        topology=_required_str_field(raw, "topology"),
        replicas=replicas,
        phase=_required_str_field(raw, "phase"),
        created_at=_required_str_field(raw, "created_at"),
        updated_at=_required_str_field(raw, "updated_at"),
        phase_reason=_optional_str_field(raw, "phase_reason"),
        operation_id=_optional_str_field(raw, "operation_id"),
        deleted_at=_optional_str_field(raw, "deleted_at"),
    )


def _deployment_counts_body(
    unified_replicas: int | None,
    prefill_replicas: int | None,
    decode_replicas: int | None,
) -> dict[str, int]:
    """Only supplied counts go on the wire, so omitted and zero stay distinct.

    Booleans are refused up front: ``True`` is an ``int`` in Python and would
    otherwise serialize as ``1``.
    """
    body: dict[str, int] = {}
    for name, value in (
        ("unified_replicas", unified_replicas),
        ("prefill_replicas", prefill_replicas),
        ("decode_replicas", decode_replicas),
    ):
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{name} must be an integer, got {value!r}")
        body[name] = value
    return body


class Model:
    """A training model with mutable in-memory weights."""

    def __init__(
        self,
        session: Session,
        model_id: str,
        training_run_id: str,
        base_model: str,
        tokenizer: Any,
        full_weight: bool = False,
    ):
        self._session = session
        self._model_id = model_id
        self._training_run_id = training_run_id
        self._base_model = base_model
        # Preserve the caller's selection for capabilities and durable RL
        # fingerprints while base_model exposes the server's canonical name.
        self._requested_base_model = base_model
        self._tokenizer = tokenizer
        self._full_weight = full_weight
        self._step = 0
        self._seq_id = 0
        # Metrics belong to this process, and `_river/runtime` counts from
        # here even when the first metric is logged later.
        self._created_pid = os.getpid()
        self._created_at = time.time()
        self._created_monotonic = time.monotonic()
        self._metrics: _run_metrics._RunMetrics | None = None
        self._metrics_lock = threading.Lock()
        self._import_report: ImportReport | None = None

    def __repr__(self) -> str:
        return (
            f"Model(training_run_id={self._training_run_id!r}, "
            f"base_model={self._base_model!r}, step={self._step})"
        )

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def base_model(self) -> str:
        return self._base_model

    @property
    def training_run_id(self) -> str:
        return self._training_run_id

    @property
    def full_weight(self) -> bool:
        """Whether this model trains every weight rather than a LoRA adapter."""
        return self._full_weight

    @property
    def tokenizer(self) -> Any:
        """The tokenizer this model was created with; pass it to a renderer."""
        return self._tokenizer

    @property
    def import_report(self) -> ImportReport | None:
        """How the last loaded checkpoint mapped onto this model's LoRA modules.

        Set by :meth:`load_weights` when it loads an imported adapter
        checkpoint; None after any other load or before the first.
        """
        return self._import_report

    @property
    def step(self) -> int:
        """Current training step.

        Advances when an optimizer step is submitted (so pipelined
        submissions observe a consistent value), not when it resolves —
        a failed or timed-out optimizer step leaves it advanced.
        """
        return self._step

    def define_metric(
        self,
        name: str,
        *,
        step_metric: str | None = None,
        hidden: bool | None = None,
    ) -> None:
        """Set River Console chart defaults for metrics matching ``name``.

        ``name`` is an exact metric name, ``*``, or a prefix ending in ``*``
        such as ``"train/*"``. An exact name wins over patterns, then the
        longest matching prefix. Calling again for the same ``name`` updates
        only the options passed. ``step_metric`` names another logged value,
        or ``_river/timestamp`` / ``_river/runtime``, to use as the x axis.
        ``hidden=True`` leaves matching metrics out of automatic charts.

        The latest definitions apply to the run's whole history; they never
        change recorded values.
        """
        self._get_metrics().define_metric(name, step_metric=step_metric, hidden=hidden)

    def log(self, data: Mapping[str, float]) -> None:
        """Record one observation of scalar metrics for this model's training run.

        ``data`` maps metric names to finite numbers. Put every related value,
        including custom coordinates, in one call: values are never carried
        over from earlier calls, and :attr:`step` is never read. Invalid data
        raises immediately. The observation is buffered and delivered to
        River Console in the background; session exit waits for delivery.
        """
        self._get_metrics().log(data)

    def _get_metrics(self) -> _run_metrics._RunMetrics:
        """This model's metrics writer, created on first use."""
        if self._metrics is not None:
            return self._metrics
        writer = _run_metrics._RunMetrics(
            training_run_id=self._training_run_id,
            api_key=self._session._client._api_key,
            user_agent=_CLIENT_IDENTIFIER,
            owner_pid=self._created_pid,
            started_at=self._created_at,
            started_monotonic=self._created_monotonic,
        )
        if os.getpid() != self._created_pid:
            # A forked child never touches the parent's locks; the writer
            # skips every call, so it is not registered for draining.
            self._metrics = writer
            return writer
        with self._metrics_lock:
            if self._metrics is None:
                self._session._metric_writers.append(writer)
                self._session._client._register_metric_writer(writer)
                self._metrics = writer
            return self._metrics

    def get_server_capabilities(self) -> ServerCapabilities:
        """Read the endpoint's public protocol support (used by RL preflight)."""
        return self._server_capabilities(timeout=None)

    def _server_capabilities(self, *, timeout: float | None) -> ServerCapabilities:
        client = self._session._client
        if timeout is None:
            capabilities = client.get_server_capabilities(
                model_name=self._requested_base_model, full_weight=self._full_weight
            )
        else:
            capabilities = client._get_server_capabilities(
                model_name=self._requested_base_model,
                full_weight=self._full_weight,
                timeout=timeout,
            )
        if self._requested_base_model == self.base_model:
            return capabilities
        # Legacy scripts can explicitly select an RL deployment while the
        # same weights also have an SFT deployment. Preserve the selected
        # deployment's capabilities without exposing its key as model identity.
        return ServerCapabilities(
            supported_models=tuple(
                self.base_model if name == self._requested_base_model else name
                for name in capabilities.supported_models
            ),
            features=capabilities.features,
            model_features={
                self.base_model: capabilities.model_features.get(
                    self._requested_base_model, frozenset()
                )
            },
        )

    def get_policy_version(self) -> PolicyVersion | None:
        """Read the last server-committed policy; legacy servers return None."""
        return PolicyVersion.from_proto(
            self._session._get_info(self._model_id).policy_version
        )

    def sync_committed_policy(self) -> PolicyVersion | None:
        """Read the server-committed policy and adopt its step as :attr:`step`.

        A full-weight RL run whose trainer crew restarts resumes from its
        newest auto checkpoint, so the committed step can fall below
        :attr:`step`. The RL trainer calls this before resuming such a run.
        """
        policy = self.get_policy_version()
        if policy is not None:
            self._step = policy.step
        return policy

    def latest_auto_checkpoint(
        self, *, model_id: str | None = None
    ) -> Checkpoint | None:
        """The newest committed auto checkpoint of a full-weight run, SFT or
        RL.

        A new run on the same base model resumes from it with
        ``load_weights(checkpoint, load_optimizer=True)``. The server keeps a
        run's newest auto checkpoint for 7 days after the run ends. Returns
        None until the run has committed one.

        Args:
            model_id: Read another model you own instead of this one, such as
                an ended run that this run resumes. Its ``model_id`` is
                ``Model.model_id``.
        """
        response = self._session._get_info(model_id or self._model_id)
        if not response.HasField("latest_auto_checkpoint"):
            return None
        auto = response.latest_auto_checkpoint
        return Checkpoint(
            path=auto.path,
            step=auto.policy_version.step,
            checkpoint_type="training",
            policy_version=PolicyVersion.from_proto(auto.policy_version),
        )

    def _next_seq_id(self) -> int:
        with _SEQ_ID_LOCK:
            self._seq_id += 1
            return self._seq_id

    def prepare_loss(self, loss: CustomLoss) -> CustomLoss:
        """Validate a loss and this session before rollouts.

        The returned loss freezes closure constants and the CPU-captured formula.
        Device-dependent Python branches are unsupported; no CUDA client is needed.
        Prepare again to change constants or check another endpoint or model.
        Actual batches and assigned workers are checked again at dispatch.
        """
        from ._loss_capture import capture_loss_graph

        if not isinstance(loss, CustomLoss):
            raise ValueError("prepare_loss requires CustomLoss with declared inputs")
        graph = capture_loss_graph(loss.objective, loss.inputs)
        return self._prepare_loss_graph(loss, graph)

    def _prepare_loss_graph(self, loss: CustomLoss, graph: bytes) -> CustomLoss:
        from dataclasses import replace

        self._session._client._rpc_with_retry(
            lambda: self._session._live_stub.PrepareLoss(
                pb2.PrepareLossRequest(
                    model_name=self.base_model, graph=graph, model_id=self.model_id
                ),
                metadata=self._session._live_metadata,
            ),
            context="Validating custom loss",
            heartbeat_check=self._session._check_heartbeat_health,
        )
        prepared = replace(loss)
        object.__setattr__(prepared, "_graph", graph)
        object.__setattr__(prepared, "_prepared_for", self)
        return prepared

    def _encode_loss_request(self, data, loss_fn, loss_config):
        custom = loss_fn if isinstance(loss_fn, CustomLoss) else None
        if isinstance(loss_fn, Loss):
            loss_fn, configured = loss_fn._resolve()
            duplicates = configured.keys() & loss_config.keys()
            if duplicates:
                raise ValueError(
                    f"loss options supplied twice: {', '.join(sorted(duplicates))}"
                )
            loss_config = {**configured, **loss_config}
        native = isinstance(data, _native_request.NativeData)
        if isinstance(loss_fn, str):
            if native and data.graph is not None:
                raise ValueError("these datums were encoded for a custom loss")
            return data, loss_fn, loss_config
        if custom is None:
            raise TypeError(
                "custom loss requires CustomLoss(fn, inputs=...) and model.prepare_loss()"
            )
        if custom._graph is None or custom._prepared_for is not self:
            raise ValueError(
                "call loss = model.prepare_loss(loss) on this model before submitting"
            )
        if loss_config:
            raise ValueError(
                "custom loss constants belong in the callable, not loss_fn_config"
            )
        if native:
            # Already encoded for this loss (``rl._native``).
            if data.graph != custom._graph:
                raise ValueError("these datums were encoded for another loss graph")
            return data, CUSTOM_LOSS_NAME, loss_config
        from ._loss_capture import encode_custom_loss_batch

        prepared = encode_custom_loss_batch(
            data,
            inputs=custom.inputs,
            graph=custom._graph,
        )
        return prepared, CUSTOM_LOSS_NAME, loss_config

    # --- Training operations ---

    def forward(
        self,
        data: list[dict],
        loss_fn: str | Loss = "cross_entropy",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        expected_policy_id: str | None = None,
        **loss_config: float,
    ) -> ForwardResult:
        """Forward pass only (compute loss, no gradients).

        Args:
            data: List of training samples, each with "input_ids" and "labels"
            loss_fn: Built-in name, BuiltinLoss, or a CustomLoss returned by prepare_loss
            timeout: Timeout in seconds
            **loss_config: Loss function configuration

        Returns:
            ForwardResult with metrics. A CustomLoss preserves its scalar
            reduction, reports declared metrics under custom/, and returns
            no per-token logprobs.
        """
        data, loss_fn, loss_config = self._encode_loss_request(
            data, loss_fn, loss_config
        )
        return self._session._forward(
            model_id=self._model_id,
            seq_id=self._next_seq_id(),
            data=data,
            loss_fn=loss_fn,
            loss_config=loss_config,
            timeout=timeout,
            **(
                {"expected_policy_id": expected_policy_id}
                if expected_policy_id is not None
                else {}
            ),
        )

    def forward_backward(
        self,
        data: list[dict],
        loss_fn: str | Loss = "cross_entropy",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        return_logprobs: bool = False,
        zero_out: bool = True,
        compute_expert_flip_metric: bool = False,
        force_routing_replay: bool = False,
        expected_policy_id: str | None = None,
        allow_routing_fallback: bool = False,
        **loss_config: float,
    ) -> ForwardResult:
        """Forward + backward pass (compute gradients).

        Args:
            data: List of training samples, each with "input_ids" and "labels"
            loss_fn: Built-in name, BuiltinLoss, or a CustomLoss returned by prepare_loss
            timeout: Timeout in seconds
            return_logprobs: Deprecated no-op. Training losses return per-token
                logprobs when the worker includes them in the result; this
                argument is accepted for older callers but is not sent to the
                server as a loss configuration key.
            zero_out: When ``gradient_accumulation`` is enabled, clear existing
                gradients before this call. Use ``True`` for the first
                micro-batch and ``False`` for subsequent micro-batches.
            compute_expert_flip_metric: When True, compares sampled expert
                routing against the training-time routing per token and MoE
                layer, then emits one scalar into
                ``ForwardResult.metrics``:
                  * ``expert_flip/per_token_expert_rate`` ∈ [0, 1] — the
                    fraction of individual top-k expert slots that differ,
                    (top_k − |intersection|) / top_k over (token, layer).
                Independent of ``force_routing_replay``. Requires per-datum
                routing keys from ``Sample.routing_datum_keys(required=True)``.
            force_routing_replay: When true, replay the sampled expert
                selection while recomputing routing weights at those experts
                with the trainer's live gate. Every datum in ``data`` must
                include the keys returned by
                ``Sample.routing_datum_keys(required=True)``.
            allow_routing_fallback: Let the server train a datum whose saved
                routing capture is lost (expired or never persisted) with
                trainer-computed routing for its microbatch, while the rest of
                the request keeps replay. Without it, a lost capture rejects
                the request. Against a server that predates this option, the
                client instead resends the rejected request without replay or
                the flip metric. Intended for restored RL data. Other errors
                still propagate.
            **loss_config: Loss function configuration. The policy-gradient
                losses (``importance_sampling``, ``ppo``, ``cispo``,
                ``echo_cispo``, ``dro``) must repeat the settings the rollouts
                were sampled with: ``logprob_temperature`` equal to the
                sampling ``temperature``, ``logprob_top_p`` equal to
                ``top_p``, and ``logprob_top_k`` equal to ``top_k`` (omit
                the filter keys for unfiltered sampling). The sampler draws
                from the tempered, filtered distribution but reports
                unfiltered logprobs; without matching values the loss trains
                a different policy than the one sampled, biasing the
                gradient. With a filter, each datum must also carry
                ``sampling_log_masses`` aligned with ``old_logprobs``: the
                ``Sample.sampling_log_masses`` returned when sampling with
                ``return_sampling_log_mass=True``, which make the importance
                ratio exact. ``rl.AsyncTrainer`` does all of this from its
                ``RolloutEngine``. A CustomLoss receives none of them.

        Returns:
            ForwardResult with metrics and logprobs when returned by the worker.
            A CustomLoss preserves its scalar reduction without the built-in
            response's per-item averaging. Its declared metrics use custom/;
            built-in loss diagnostics and per-token logprobs are not returned.

        Requests larger than the 1 GiB upload limit, or larger than 2 GiB
        less 64 MiB once their image handles resolve (each distinct handle
        once), are split at datum boundaries into sequential
        gradient-accumulation sub-batches. A datum is never split: one over
        that limit once its handles resolve, counting every occurrence,
        raises ``RiverError`` before anything is submitted. The
        first sub-batch honors ``zero_out``; later sub-batches retain its
        gradients. A failed sub-batch stops the sequence and this method does
        not submit an optimizer step. ``timeout`` applies to each submitted
        sub-batch, so the total operation can take up to the number of chunks
        times ``timeout``. Split requests return only metrics the client can
        combine exactly across sub-batches; per-sub-batch-only metrics are
        omitted. A CustomLoss reduces within each example, so its split
        ``loss`` and ``custom/`` metrics are sums over every sub-batch.
        """
        data, loss_fn, loss_config = self._encode_loss_request(
            data, loss_fn, loss_config
        )
        _require_ids_only_routing_replay(force_routing_replay)
        _warn_return_logprobs_ignored(return_logprobs)
        request, plan = self._new_forward_backward_request(
            data=data,
            expected_policy_id=expected_policy_id,
            loss_fn=loss_fn,
            loss_config=dict(loss_config),
            gradient_accumulation=True,
            init_gradients=zero_out,
            compute_expert_flip_metric=compute_expert_flip_metric,
            force_routing_replay=force_routing_replay,
            allow_routing_fallback=allow_routing_fallback,
        )
        if not plan.needs_sub_batches:
            request.seq_id = self._next_seq_id()
            chunk = self._session._single_forward_backward_chunk(request, data, plan)
            result = self._submit_forward_backward_request(
                chunk,
                timeout=timeout,
                allow_routing_fallback=allow_routing_fallback,
            ).result()
            # PendingOp.result() is typed as the union of op results; this
            # PendingOp was built with the forward-backward parser.
            return cast("ForwardResult", result)

        return self._run_forward_backward_sub_batches(
            request,
            data=data,
            plan=plan,
            timeout=timeout,
            allow_routing_fallback=allow_routing_fallback,
        )

    def optim_step(
        self,
        lr: float,
        beta1: float = 0.9,
        beta2: float = 0.999,
        eps: float = 1e-8,
        weight_decay: float = 0.0,
        grad_clip_norm: float | None = None,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        expected_policy_id: str | None = None,
        idempotency_key: str | None = None,
        gradient_scale: float | None = None,
    ) -> OptimStepResult:
        """Apply gradients with Adam optimizer.

        On a full-weight run whose last automatic checkpoint failed, the
        server saves again before the step's first ``forward_backward`` (or
        before a step with none) and refuses it if that save fails too,
        raising :class:`~river_client.types.AutoCheckpointFailedError`.

        Args:
            lr: Learning rate
            beta1: Adam beta1
            beta2: Adam beta2
            eps: Adam epsilon
            weight_decay: Weight decay
            grad_clip_norm: Gradient clipping norm (None to disable)
            gradient_scale: Multiply accumulated gradients before clipping/Adam.
            timeout: Timeout in seconds

        Returns:
            OptimStepResult with metrics (step, lr, grad_norm, grad_norm_finite)
        """
        result = self.submit_optim_step(
            lr,
            beta1=beta1,
            beta2=beta2,
            eps=eps,
            weight_decay=weight_decay,
            grad_clip_norm=grad_clip_norm,
            **(
                {"gradient_scale": gradient_scale} if gradient_scale is not None else {}
            ),
            **(
                {"idempotency_key": idempotency_key}
                if idempotency_key is not None
                else {}
            ),
            **(
                {"expected_policy_id": expected_policy_id}
                if expected_policy_id is not None
                else {}
            ),
            timeout=timeout,
        ).result()
        # PendingOp.result() is typed as the union of op results; this
        # PendingOp was built with the optim-step parser.
        return cast("OptimStepResult", result)

    def train_step(
        self,
        data: list[dict],
        lr: float,
        *,
        loss_fn: str | Loss = "cross_entropy",
        beta1: float = 0.9,
        beta2: float = 0.999,
        eps: float = 1e-8,
        weight_decay: float = 0.0,
        grad_clip_norm: float | None = None,
        compute_expert_flip_metric: bool = False,
        force_routing_replay: bool = False,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        **loss_config: float,
    ) -> tuple[ForwardResult, OptimStepResult]:
        """Complete training step: forward+backward plus optimizer update.

        Submits forward+backward and the optimizer step back-to-back —
        the server runs them in order as one pipelined unit, without a
        client round trip in between — then waits for both results. See
        :meth:`forward_backward` and :meth:`optim_step` for the full
        parameter reference.

        The error path differs from calling ``forward_backward()`` then
        ``optim_step()``: the optimizer step is already submitted when
        forward-backward resolves, so if forward-backward fails, this
        call raises its error while the optimizer step still runs
        server-side and ``Model.step`` has already advanced. Callers
        that need to inspect both outcomes should use
        :meth:`submit_train_step`.

        A train step is a complete step: gradients are always cleared
        first. For micro-batch gradient accumulation, use
        ``submit_forward_backward(zero_out=...)`` and
        ``submit_optim_step`` directly.

        For a request larger than the 1 GiB upload limit, the client waits for
        each accumulated forward/backward sub-batch before submitting the
        optimizer step. Smaller requests retain the normal pipelined path.
        The forward/backward result from a split request includes only metrics
        the client can combine exactly across its sub-batches.

        Args:
            data: List of training samples, each with "input_ids" and "labels"
            lr: Learning rate
            **loss_config: Loss function configuration; RL losses must match
                the rollout sampling settings, see :meth:`forward_backward`.

        Returns:
            Tuple of (ForwardResult, OptimStepResult).
        """
        data, loss_fn, loss_config = self._encode_loss_request(
            data, loss_fn, loss_config
        )
        self._reject_train_step_forward_backward_kwargs(loss_config)
        _require_ids_only_routing_replay(force_routing_replay)
        request, plan = self._new_forward_backward_request(
            data=data,
            loss_fn=loss_fn,
            loss_config=dict(loss_config),
            gradient_accumulation=True,
            init_gradients=True,
            compute_expert_flip_metric=compute_expert_flip_metric,
            force_routing_replay=force_routing_replay,
        )
        if plan.needs_sub_batches:
            fb_result = self._run_forward_backward_sub_batches(
                request, data=data, plan=plan, timeout=timeout
            )
            optim_result = self.optim_step(
                lr,
                beta1=beta1,
                beta2=beta2,
                eps=eps,
                weight_decay=weight_decay,
                grad_clip_norm=grad_clip_norm,
                timeout=timeout,
            )
            return fb_result, optim_result

        request.seq_id = self._next_seq_id()
        chunk = self._session._single_forward_backward_chunk(request, data, plan)
        fb, optim = self._submit_train_step_from_forward_backward_request(
            chunk,
            lr=lr,
            beta1=beta1,
            beta2=beta2,
            eps=eps,
            weight_decay=weight_decay,
            grad_clip_norm=grad_clip_norm,
            timeout=timeout,
        )
        # PendingOp.result() is typed as the union of op results; the pair
        # was built with the forward-backward and optim-step parsers.
        return cast("ForwardResult", fb.result()), cast(
            "OptimStepResult", optim.result()
        )

    # --- Async / pipelined operations ---

    def submit_forward_backward(
        self,
        data: list[dict],
        loss_fn: str | Loss = "cross_entropy",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        return_logprobs: bool = False,
        zero_out: bool = True,
        compute_expert_flip_metric: bool = False,
        force_routing_replay: bool = False,
        expected_policy_id: str | None = None,
        allow_routing_fallback: bool = False,
        before_submit: Callable[[], None] | None = None,
        **loss_config: float,
    ) -> PendingOp:
        """Submit forward+backward without blocking. Returns a PendingOp.

        Call ``pending.result()`` later to get the ForwardResult.
        This enables pipelining: submit step N+1 while step N is still running.
        See :meth:`Model.forward_backward` for the full kwarg reference.

        When submitting multiple micro-batches before ``submit_optim_step``, use
        ``zero_out=True`` for the first one and ``False`` for later submissions.

        ``timeout`` bounds the submit RPC and, separately, the wait inside
        ``pending.result()``.

        Requests larger than the 1 GiB upload limit must use the synchronous
        :meth:`forward_backward` method so the client can keep later
        sub-batches and any optimizer step behind successful earlier ones.

        ``before_submit``, if given, is called once the request's body is
        uploaded and before the request is sent, which waits for it to
        return: the body uploads while another operation of the model must
        reach the server first (it runs the model's operations in the order
        it receives them).
        """
        data, loss_fn, loss_config = self._encode_loss_request(
            data, loss_fn, loss_config
        )
        _require_ids_only_routing_replay(force_routing_replay)
        _warn_return_logprobs_ignored(return_logprobs)
        request, plan = self._new_forward_backward_request(
            data=data,
            expected_policy_id=expected_policy_id,
            loss_fn=loss_fn,
            loss_config=dict(loss_config),
            gradient_accumulation=True,
            init_gradients=zero_out,
            compute_expert_flip_metric=compute_expert_flip_metric,
            force_routing_replay=force_routing_replay,
            allow_routing_fallback=allow_routing_fallback,
        )
        if plan.needs_sub_batches:
            # Custom-loss encoding keeps one datum per example, so these
            # slices index the caller's datums.
            raise _ForwardBackwardNeedsSubBatches(
                "forward_backward batch exceeds the 1 GiB upload limit or the "
                "resolved request limit; use "
                "forward_backward() so the client can submit accumulated "
                "sub-batches sequentially",
                plan.sub_batch_slices(request),
            )
        request.seq_id = self._next_seq_id()
        chunk = self._session._single_forward_backward_chunk(request, data, plan)
        return self._submit_forward_backward_request(
            chunk,
            timeout=timeout,
            allow_routing_fallback=allow_routing_fallback,
            before_submit=before_submit,
        )

    def _new_forward_backward_request(
        self,
        *,
        data: list[dict],
        expected_policy_id: str | None = None,
        loss_fn: str,
        loss_config: dict[str, float],
        gradient_accumulation: bool,
        init_gradients: bool,
        compute_expert_flip_metric: bool,
        force_routing_replay: bool,
        allow_routing_fallback: bool = False,
    ) -> tuple[pb2.ForwardBackwardRequest, _ForwardBackwardRequestPlan]:
        request = self._session._build_forward_backward_request(
            model_id=self._model_id,
            # Do not consume the model sequence until the request is accepted:
            # submit_* rejects oversized requests synchronously.
            seq_id=self._seq_id + 1,
            loss_fn=loss_fn,
            loss_config=loss_config,
            gradient_accumulation=gradient_accumulation,
            init_gradients=init_gradients,
            compute_expert_flip_metric=compute_expert_flip_metric,
            force_routing_replay=force_routing_replay,
        )
        if expected_policy_id is not None:
            request.expected_policy_id = expected_policy_id
        if allow_routing_fallback:
            request.forward_backward_input.allow_routing_fallback = True
        plan = self._session._plan_forward_backward_request(request, data)
        return request, plan

    def _submit_forward_backward_request(
        self,
        piece: _ForwardBackwardPiece,
        *,
        timeout: float,
        allow_routing_fallback: bool = False,
        before_submit: Callable[[], None] | None = None,
    ) -> PendingOp:
        if before_submit is not None:
            # Its failure is the caller's, never a rejection of this request:
            # it must not resend the request without what it waited for.
            before_submit = _caller_step(before_submit)
        try:
            request_id = self._session._submit_forward_backward_request(
                _sendable(piece),
                request_size=piece.size,
                timeout=timeout,
                **({} if before_submit is None else {"before_submit": before_submit}),
            )
        except _CallerStepFailed as failed:
            raise failed.__cause__ from None
        except RiverConnectionError as error:
            replaying = (
                allow_routing_fallback
                and piece.request.forward_backward_input.force_routing_replay
            )
            if replaying and _routing_capture_unavailable(error):
                reason = "Saved routing captures are unavailable"
            elif replaying and _routing_chunks_unreadable(error, piece):
                reason = "This API server cannot read routing chunk lists"
            else:
                raise
            # No request was admitted, so reuse its sequence ID and gradient
            # reset flag. Never retry after PendingOp.result(): GPU work may
            # already have run. This also keeps earlier upload chunks intact.
            fallback = piece.without_routing()
            warnings.warn(
                f"{reason}; retrying this backward "
                "request with trainer-computed routing and no expert-flip metric.",
                RuntimeWarning,
                stacklevel=2,
            )
            request_id = self._session._submit_forward_backward_request(
                _sendable(fallback), request_size=fallback.size, timeout=timeout
            )
            resent = True
        else:
            resent = False
        pending = PendingOp(
            request_id=request_id,
            _session=self._session,
            _model_id=self._model_id,
            _parse_result=self._session._forward_backward_result,
            _timeout=timeout,
        )
        # Whether this client resent the request without routing replay
        # because the server refused its saved captures (a server that
        # supports allow_routing_fallback falls back in place, per datum,
        # and reports nothing here). Callers count these resends.
        pending.resent_without_routing = resent
        return pending

    def _run_forward_backward_sub_batches(
        self,
        request: pb2.ForwardBackwardRequest,
        *,
        data: list[dict],
        plan: _ForwardBackwardRequestPlan,
        timeout: float,
        allow_routing_fallback: bool = False,
    ) -> ForwardResult:
        results: list[ForwardResult] = []
        chunk_sizes: list[int] = []
        for chunk_index, (chunk, chunk_size) in enumerate(
            self._session._iter_forward_backward_sub_batches(request, data, plan)
        ):
            chunk.request.seq_id = self._next_seq_id()
            if chunk_index:
                chunk.request.forward_backward_input.init_gradients = False
            result = self._submit_forward_backward_request(
                chunk,
                timeout=timeout,
                allow_routing_fallback=allow_routing_fallback,
            ).result()
            results.append(cast("ForwardResult", result))
            chunk_sizes.append(chunk_size)
        return _merge_forward_backward_sub_batch_results(
            results,
            chunk_sizes,
            custom=request.forward_backward_input.loss_fn == CUSTOM_LOSS_NAME,
        )

    def submit_optim_step(
        self,
        lr: float,
        beta1: float = 0.9,
        beta2: float = 0.999,
        eps: float = 1e-8,
        weight_decay: float = 0.0,
        grad_clip_norm: float | None = None,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        expected_policy_id: str | None = None,
        idempotency_key: str | None = None,
        gradient_scale: float | None = None,
    ) -> PendingOp:
        """Submit optimizer step without blocking. Returns a PendingOp.

        Call ``pending.result()`` later to get the OptimStepResult.
        ``Model.step`` advances at submit time, even if the operation
        later fails.
        """
        request_id = self._session._submit_optim_step(
            model_id=self._model_id,
            seq_id=self._next_seq_id(),
            lr=lr,
            beta1=beta1,
            beta2=beta2,
            eps=eps,
            weight_decay=weight_decay,
            grad_clip_norm=grad_clip_norm,
            **(
                {"gradient_scale": gradient_scale} if gradient_scale is not None else {}
            ),
            **(
                {"idempotency_key": idempotency_key}
                if idempotency_key is not None
                else {}
            ),
            **(
                {"expected_policy_id": expected_policy_id}
                if expected_policy_id is not None
                else {}
            ),
        )
        self._step += 1
        return PendingOp(
            request_id=request_id,
            _session=self._session,
            _model_id=self._model_id,
            _parse_result=self._session._optim_step_result,
            _timeout=timeout,
        )

    def submit_train_step(
        self,
        data: list[dict],
        lr: float,
        *,
        loss_fn: str | Loss = "cross_entropy",
        beta1: float = 0.9,
        beta2: float = 0.999,
        eps: float = 1e-8,
        weight_decay: float = 0.0,
        grad_clip_norm: float | None = None,
        compute_expert_flip_metric: bool = False,
        force_routing_replay: bool = False,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        **loss_config: float,
    ) -> tuple[PendingOp, PendingOp]:
        """Submit a complete training step without blocking.

        Fires forward+backward and the optimizer step back-to-back; the
        server runs them in submission order per model. Returns the two
        PendingOps as ``(forward_backward, optim_step)``.

        Because both are submitted up front, a failed forward-backward
        does not cancel the already-submitted optimizer step.
        ``Model.step`` advances at submit time. See
        :meth:`Model.train_step` for the full kwarg reference.

        Requests larger than the 1 GiB upload limit must use
        :meth:`train_step`, which waits for all accumulated sub-batches before
        submitting the optimizer step.
        """
        data, loss_fn, loss_config = self._encode_loss_request(
            data, loss_fn, loss_config
        )
        self._reject_train_step_forward_backward_kwargs(loss_config)
        _require_ids_only_routing_replay(force_routing_replay)
        request, plan = self._new_forward_backward_request(
            data=data,
            loss_fn=loss_fn,
            loss_config=dict(loss_config),
            gradient_accumulation=True,
            init_gradients=True,
            compute_expert_flip_metric=compute_expert_flip_metric,
            force_routing_replay=force_routing_replay,
        )
        if plan.needs_sub_batches:
            raise RiverError(
                "forward_backward batch exceeds the 1 GiB upload limit or the "
                "resolved request limit; use "
                "train_step() so the client can submit accumulated sub-batches "
                "before the optimizer step"
            )
        request.seq_id = self._next_seq_id()
        chunk = self._session._single_forward_backward_chunk(request, data, plan)
        return self._submit_train_step_from_forward_backward_request(
            chunk,
            lr=lr,
            beta1=beta1,
            beta2=beta2,
            eps=eps,
            weight_decay=weight_decay,
            grad_clip_norm=grad_clip_norm,
            timeout=timeout,
        )

    @staticmethod
    def _reject_train_step_forward_backward_kwargs(
        loss_config: dict[str, float],
    ) -> None:
        # These read as forward_backward kwargs but would otherwise ship
        # silently as loss-config floats while gradients are still cleared.
        for reserved in ("zero_out", "return_logprobs"):
            if reserved in loss_config:
                raise TypeError(
                    f"train_step does not accept {reserved!r}; a train step "
                    "always clears gradients first — for micro-batch "
                    "accumulation use submit_forward_backward(zero_out=...) "
                    "and submit_optim_step directly"
                )

    def _submit_train_step_from_forward_backward_request(
        self,
        request: _ForwardBackwardPiece,
        *,
        lr: float,
        beta1: float,
        beta2: float,
        eps: float,
        weight_decay: float,
        grad_clip_norm: float | None,
        timeout: float,
    ) -> tuple[PendingOp, PendingOp]:
        fb = self._submit_forward_backward_request(request, timeout=timeout)
        optim = self.submit_optim_step(
            lr,
            beta1=beta1,
            beta2=beta2,
            eps=eps,
            weight_decay=weight_decay,
            grad_clip_norm=grad_clip_norm,
            timeout=timeout,
        )
        return fb, optim

    # --- Sampling ---

    def sample(
        self,
        prompts: str | list[str] | None = None,
        *,
        num_samples: int = 1,
        max_tokens: int = 256,
        temperature: float = 1.0,
        top_p: float = 1.0,
        top_k: int = -1,
        stop: list[str] | None = None,
        seed: int | None = None,
        seeds: list[int] | None = None,
        return_prompt_logprobs: bool = False,
        return_prompt_token_ids: bool = False,
        logprobs: int | None = None,
        return_sampling_log_mass: bool = False,
        images: list[Image] | list[list[Image]] | None = None,
        return_expert_routing: bool = False,
        routing_start: RoutingStart | Sequence[RoutingStart] = None,
        routing_key: str | Sequence[str | None] | None = None,
        prompt_token_ids: list[int] | list[list[int]] | None = None,
        model_input: list[dict] | list[list[dict]] | None = None,
        metrics_type: str = "",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        poll_interval: float = _SAMPLE_POLL_INTERVAL_SECS,
    ) -> list[list[Sample]]:
        """Sample from the current in-memory training weights.

        Generates text using the model's current weights, without
        needing to save a checkpoint first. Per-token logprobs are
        always returned.

        Args:
            prompts: Single prompt string or list of prompts.
                Mutually exclusive with ``prompt_token_ids``.
            num_samples: Number of independent samples per prompt.
            max_tokens: Maximum tokens to generate per sample.
            temperature: Sampling temperature.
            top_p: Nucleus sampling threshold.
            top_k: Top-k sampling (-1 = disabled).
            stop: Stop sequences.
            seed: Random seed (varied per sample automatically).
            seeds: Exact per-prompt/sample seeds. Mutually exclusive with
                ``seed`` and ordered by prompt then sample.
            return_prompt_logprobs: Whether to return prompt token logprobs.
            return_prompt_token_ids: Return the prompt token IDs the
                sampler ran in ``Sample.prompt_token_ids`` without
                computing prompt logprobs (which imply them). Needed with
                text or image prompts when the caller wants the server's
                tokenization; requires the model's ``prompt_token_echo_v1``
                capability. With ``return_expert_routing`` and token-form
                prompts without images, ``Sample.prompt_token_ids`` reports
                the submitted IDs without this flag.
            logprobs: If set to ``K > 0``, request the top-K alternative
                logprobs at each output position (and, when
                ``return_prompt_logprobs=True``, at each prompt position).
                Off by default — enabling it roughly halves server
                throughput for small serialization gain, so it's opt-in.
            return_sampling_log_mass: Also return ``Sample.sampling_log_masses``:
                per output token, the log of the tempered probability mass in
                the top-k/top-p set it was drawn from, so
                ``exp(logprob - log_mass)`` is its sampled probability.
            images: Optional raw image bytes (PNG / JPEG) for
                multimodal sampling. Accepts ``list[Image]`` (broadcast
                the same image set to every prompt) or
                ``list[list[Image]]`` (per-prompt explicit). Bytes
                are sent to the inference backend as image data.
                Most ergonomic source: ``**Qwen35VLRenderer.build_sample_prompt(messages).to_kwargs()``,
                which emits ``{"prompt", "images"}``. The image format is
                inferred from the bytes' magic header, so no separate format
                hint is sent over the wire.
            return_expert_routing: Capture per-token MoE expert routing
                during this sampling call. When available, each
                :class:`Sample` exposes an ``.expert_routing`` object that can
                be round-tripped into training data with
                ``sample.routing_datum_keys(required=True)`` before calling
                ``forward_backward(force_routing_replay=...)`` or
                ``forward_backward(compute_expert_flip_metric=True)``.
            routing_start: Store a routing chunk instead of the whole
                sequence. ``None`` (the default) captures the whole
                sequence. An integer stores the rows from that position of
                the prompt-plus-output sequence on; ``"generated"`` stores
                only the rows that produced the generated tokens. Pass one
                value, or a list with one value per prompt. Requires
                ``return_expert_routing=True`` and a model that lists the
                ``routing_chunks_v1`` feature; without it the call raises
                before sending. ``Sample.expert_routing.chunk_start`` and
                ``.end`` report the stored range. In a multi-turn
                conversation, sample the first turn with ``0`` and each
                later turn with the previous sample's
                ``expert_routing.end``, then build the datum keys with
                :func:`river_client.routing_chunk_datum_keys`.
            prompt_token_ids: Pre-tokenized prompt(s) — a flat
                ``list[int]`` (one prompt) or ``list[list[int]]`` (one
                entry per prompt). Mutually exclusive with ``prompts``.
                Ids are forwarded verbatim for sampling, bypassing
                server-side tokenization, so the sampled continuation is
                conditioned on exactly these ids (no training/sampling
                tokenization skew). Ids must be valid for this model's
                vocabulary. May be combined with ``images`` using the
                same single-placeholder convention as text prompts: one
                un-expanded ``<|image_pad|>``-style token id per image,
                in ``images`` order — the placeholder count must match
                the image count exactly (a surplus of images is silently
                dropped by the backend otherwise).
            model_input: Training-style chunk list(s) — the same
                ``[{"type": "text", "tokens": [...]}, {"type": "image",
                "data": bytes, ...}, ...]`` shape ``forward_backward``
                accepts, for one prompt (``list[dict]``) or a batch
                (``list[list[dict]]``). Lowered client-side to
                ``prompt_token_ids`` + ``images`` (each image chunk
                becomes one un-expanded placeholder token). Mutually
                exclusive with ``prompts`` / ``prompt_token_ids`` /
                ``images``. ``expected_tokens`` and ``format`` on image
                chunks are accepted and ignored; to validate the
                backend's image expansion against ``expected_tokens``,
                pass ``return_prompt_token_ids=True`` and count
                placeholder ids in the echoed ``Sample.prompt_token_ids``.
            metrics_type: Opaque server-interpreted token enabling extra
                scalar metrics on the response. Unrecognized values are
                silently ignored; when recognized, per-result metrics
                appear on ``Sample.metrics``.
            timeout: Timeout in seconds for the entire operation
                (includes server-side wait for LoRA slot availability).
            poll_interval: Seconds between completion polls once the
                request is in flight. The default (1s) suits ad-hoc
                sampling; tight RL loops that immediately consume the
                results can lower it to shave the post-completion
                notice lag off every step.

        Returns:
            ``list[list[Sample]]`` — outer list is per-prompt,
            inner list is per-sample. Each :class:`Sample` has
            ``.tokens``, ``.text``, ``.logprobs``, and ``.stop_reason``.
        """
        return self.submit_sample(
            prompts,
            num_samples=num_samples,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            stop=stop,
            seed=seed,
            seeds=seeds,
            return_prompt_logprobs=return_prompt_logprobs,
            return_prompt_token_ids=return_prompt_token_ids,
            logprobs=logprobs,
            return_sampling_log_mass=return_sampling_log_mass,
            images=images,
            return_expert_routing=return_expert_routing,
            routing_start=routing_start,
            routing_key=routing_key,
            prompt_token_ids=prompt_token_ids,
            model_input=model_input,
            metrics_type=metrics_type,
            timeout=timeout,
            poll_interval=poll_interval,
        ).result()

    def submit_sampling_batch(
        self,
        prompts: str | list[str] | None = None,
        *,
        num_samples: int = 1,
        max_tokens: int = 256,
        temperature: float = 1.0,
        top_p: float = 1.0,
        top_k: int = -1,
        stop: list[str] | None = None,
        seed: int | None = None,
        seeds: list[int] | None = None,
        return_prompt_logprobs: bool = False,
        return_prompt_token_ids: bool = False,
        logprobs: int | None = None,
        return_sampling_log_mass: bool = False,
        images: list[Image] | list[list[Image]] | None = None,
        return_expert_routing: bool = False,
        routing_start: RoutingStart | Sequence[RoutingStart] = None,
        routing_key: str | Sequence[str | None] | None = None,
        prompt_token_ids: list[int] | list[list[int]] | None = None,
        model_input: list[dict] | list[list[dict]] | None = None,
        idempotency_key: str | None = None,
        pinned_policy_id: str | None = None,
        policy_selection: str = "ordered",
        retained_kv_groups: list[str] | None = None,
        kv_cache_policy: dict | None = None,
        metrics_type: str = "",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        poll_interval: float = 0.1,
    ) -> PendingSamplingBatch:
        """Submit up to 128 independent samples in one RPC.

        Uses the new sampling transport; requires server support. Consume
        ``pending.as_completed()`` to receive individual successes/failures.
        ``policy_selection="ordered"`` preserves training-queue ordering.
        ``policy_selection="latest_snapshot"`` samples independently of queued
        or running training work. For LoRA it selects an immutable committed
        snapshot published with ``save_weights(mode="inference", immutable=True)``.
        For full-weight RL it uses the run's sampler weights published with
        ``save_weights(mode="publish")``; these may update during generation,
        and token policy spans report the weights actually used. Missing
        published weights fail explicitly. Sampling may lag the training head.
        ``pinned_policy_id`` continues a LoRA policy snapshot; full-weight live
        sampling cannot pin a policy. Pins cannot accompany ``latest_snapshot``.
        Alternatively, ``retained_kv_groups`` supplies one trajectory UUID per
        independent sample (including the num_samples expansion) and permits
        earlier-policy KV within ``kv_cache_policy``: max_staleness (updates),
        anchor_policy_id, previous_policy_id, and refill_on_limit (bool).
        Continuations echo the prior result's cache origin and sampling policy.
        Check Sample.retained_kv for worker acknowledgement.
        ``return_prompt_token_ids`` echoes canonical IDs without requesting
        prompt logprobs, preserving prefix-cache eligibility.
        Other arguments match ``sample``. Existing ``submit_sample`` retains
        its whole-batch future behavior.
        """
        return _submit_independent_samples(
            self._session,
            prompts,
            num_samples=num_samples,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            stop=stop,
            seed=seed,
            seeds=seeds,
            return_prompt_logprobs=return_prompt_logprobs,
            return_prompt_token_ids=return_prompt_token_ids,
            logprobs=logprobs,
            return_sampling_log_mass=return_sampling_log_mass,
            images=images,
            return_expert_routing=return_expert_routing,
            routing_start=routing_start,
            routing_key=routing_key,
            prompt_token_ids=prompt_token_ids,
            model_input=model_input,
            idempotency_key=idempotency_key,
            pinned_policy_id=pinned_policy_id,
            policy_selection=policy_selection,
            retained_kv_groups=retained_kv_groups,
            kv_cache_policy=kv_cache_policy,
            metrics_type=metrics_type,
            timeout=timeout,
            poll_interval=poll_interval,
            model=self,
        )

    def submit_sample(
        self,
        prompts: str | list[str] | None = None,
        *,
        num_samples: int = 1,
        max_tokens: int = 256,
        temperature: float = 1.0,
        top_p: float = 1.0,
        top_k: int = -1,
        stop: list[str] | None = None,
        seed: int | None = None,
        seeds: list[int] | None = None,
        return_prompt_logprobs: bool = False,
        return_prompt_token_ids: bool = False,
        logprobs: int | None = None,
        return_sampling_log_mass: bool = False,
        images: list[Image] | list[list[Image]] | None = None,
        return_expert_routing: bool = False,
        routing_start: RoutingStart | Sequence[RoutingStart] = None,
        routing_key: str | Sequence[str | None] | None = None,
        prompt_token_ids: list[int] | list[list[int]] | None = None,
        model_input: list[dict] | list[list[dict]] | None = None,
        metrics_type: str = "",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        poll_interval: float = _SAMPLE_POLL_INTERVAL_SECS,
    ) -> PendingSample:
        """Submit sampling from current training weights without waiting.

        See :meth:`Model.sample` for the full kwarg reference.
        """
        operation_started_at = time.monotonic()
        prompts, prompt_token_ids, images = _resolve_model_input(
            model_input,
            prompts=prompts,
            prompt_token_ids=prompt_token_ids,
            images=images,
            tokenizer=self._tokenizer,
        )
        prompt_list, prompt_dicts = _build_sample_prompt_dicts(
            prompts,
            num_samples=num_samples,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            stop=stop,
            seed=seed,
            seeds=seeds,
            return_prompt_logprobs=return_prompt_logprobs,
            return_prompt_token_ids=return_prompt_token_ids,
            logprobs=logprobs,
            return_sampling_log_mass=return_sampling_log_mass,
            images=images,
            return_expert_routing=return_expert_routing,
            routing_start=routing_start,
            routing_key=routing_key,
            prompt_token_ids=prompt_token_ids,
        )
        submit_timeout = timeout - (time.monotonic() - operation_started_at)
        if submit_timeout <= 0:
            raise RiverTimeoutError(
                f"Sampling timed out after {timeout}s before submission"
            )
        if _routing_starts(prompt_dicts) is not None:
            self._session._require_routing_chunks(
                self.base_model,
                partial(self._server_capabilities, timeout=submit_timeout),
            )
        request_id = self._session._submit_sample_batched_from_training(
            model_id=self._model_id,
            prompts=prompt_dicts,
            metrics_type=metrics_type,
            timeout=submit_timeout,
        )
        remaining_timeout = timeout - (time.monotonic() - operation_started_at)
        if remaining_timeout <= 0:
            raise RiverTimeoutError(
                f"Operation {request_id} timed out after {timeout}s",
                request_id=request_id,
            )
        model_step = self._step

        def parse_result(response: pb2.InferenceResponse) -> list[list[Sample]]:
            return _group_sample_dicts(
                self._session._inference_to_dicts(response),
                num_prompts=len(prompt_list),
                num_samples=num_samples,
                tokenizer=self._tokenizer,
                max_tokens=max_tokens,
                model_step=model_step,
                request_id=request_id,
                return_prompt_logprobs=return_prompt_logprobs,
                return_prompt_token_ids=(
                    return_prompt_logprobs or return_prompt_token_ids
                ),
                return_sampling_log_mass=return_sampling_log_mass,
                submitted_prompt_token_ids=_routing_prompt_token_ids(
                    prompt_dicts, return_expert_routing
                ),
                routing_starts=_routing_starts(prompt_dicts),
            )

        return PendingSample(
            request_id=request_id,
            _session=self._session,
            _model_id=self._model_id,
            _timeout=remaining_timeout,
            _poll_interval=poll_interval,
            _parse_result=parse_result,
        )

    def chat_complete(
        self,
        messages: list[dict],
        *,
        timeout: float | None = None,
        **kwargs,
    ) -> ChatCompleteResult:
        """OpenAI-compatible chat completion from current training weights.

        Like ``model.sample()`` but using the OpenAI chat-completions format
        instead of raw prompts.

        Args:
            messages: OpenAI-format messages list
                (e.g. ``[{"role": "user", "content": "Hello"}]``).
            timeout: Timeout in seconds.
            **kwargs: Extra fields for the OpenAI request body
                (e.g. ``max_tokens``, ``temperature``, ``tools``).

        Returns:
            ChatCompleteResult with ``response_json`` (full OpenAI-format
            JSON string) and ``status_code``.
        """
        return self._session._client.chat_complete_from_training(
            messages,
            model_id=self._model_id,
            timeout=timeout,
            **kwargs,
        )

    # --- Weights management ---

    def submit_save_weights(
        self,
        name: str,
        mode: str = "training",
        *,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        ttl: datetime.timedelta | None = None,
        immutable: bool = False,
        expected_policy_id: str | None = None,
        durable: bool = True,
    ) -> PendingOp:
        """Enqueue a checkpoint at this position in the model's operation stream.

        The returned operation resolves to a complete :class:`Checkpoint`.
        Submission finishes before subsequent training operations are enqueued;
        waiting for export completion can run independently of training.
        Arguments have the same meaning as :meth:`save_weights`.
        """
        if mode not in ("training", "inference", "publish"):
            raise ValueError(f"Invalid checkpoint mode {mode!r}")
        ttl_seconds = int(ttl.total_seconds()) if ttl is not None else None
        if ttl_seconds is not None and ttl_seconds <= 0:
            raise ValueError("ttl must be positive")
        step = self._step
        request_id = self._session._submit_save_weights(
            model_id=self._model_id,
            seq_id=self._next_seq_id(),
            name=f"{self._training_run_id}/{name}",
            mode=mode,
            ttl_seconds=ttl_seconds,
            immutable=immutable,
            expected_policy_id=expected_policy_id,
            durable=durable,
        )
        return self.resume_save_weights(
            request_id, step=step, mode=mode, timeout=timeout
        )

    def resume_save_weights(
        self,
        request_id: str,
        *,
        step: int,
        mode: str = "inference",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> PendingOp:
        """Reattach to a previously submitted checkpoint without saving new weights."""
        return PendingOp(
            request_id=request_id,
            _session=self._session,
            _model_id=self._model_id,
            _parse_result=partial(
                self._session._save_weights_result, step=step, mode=mode
            ),
            _timeout=timeout,
        )

    def save_weights(
        self,
        name: str,
        mode: str = "training",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        ttl: datetime.timedelta | None = None,
        immutable: bool = False,
        expected_policy_id: str | None = None,
        durable: bool = True,
    ) -> Checkpoint:
        """Save a checkpoint of the current model weights.

        On a full-weight run, every ``"training"`` and ``"inference"`` save
        requires ``immutable=True``, and the server refuses a save that would
        leave less than its free-space floor free on shared storage: the
        request fails with error category ``storage_floor`` and a message
        stating the run's checkpoint usage. A full-weight training checkpoint
        cannot be downloaded; download the run's HF export instead.

        Args:
            name: Checkpoint name (e.g. ``"final"`` or ``"step_000100"``).
            mode: ``"training"`` saves optimizer state (for training
                continuation). ``"inference"`` saves a checkpoint to sample
                from: PEFT format on a LoRA run, a Hugging Face export on a
                full-weight RL run (one at a time and, by default, at most one
                per 30 minutes; a refusal carries the ``river-error-code``
                ``export_in_progress`` or ``export_too_soon``). A full-weight
                SFT run refuses it. ``"publish"`` pushes the current weights
                of a full-weight RL run to the run's sampler and stores
                nothing; the returned checkpoint has an empty path.
            timeout: Timeout in seconds.
            ttl: Lifetime before the checkpoint is reaped. Applies to explicit
                user-saved checkpoints in both modes; when omitted, the server
                default is 1 year for durable saves and 24 hours for NFS-only
                saves. 1 year is the maximum — the server
                rejects a longer ``ttl``.
            immutable: Save a distinct checkpoint version instead of overwriting
                the name. Required for full-weight ``"training"`` and
                ``"inference"`` saves; repeated names return different
                checkpoint paths, each with its own retention.
            durable: Upload to cloud storage. If False, keep the checkpoint
                only on shared NFS until its TTL expires, with no cloud copy.
                Changing durability requires a new name or ``immutable=True``.
                A full-weight ``"training"`` save stays on NFS either way:
                ``durable`` selects only its default TTL.

        Returns:
            Checkpoint object with ``river://`` path.
        """
        if mode not in ("training", "inference", "publish"):
            raise ValueError(
                f"Invalid mode {mode!r}. Must be 'training', 'inference' or 'publish'."
            )

        ttl_seconds: int | None = None
        if ttl is not None:
            ttl_seconds = int(ttl.total_seconds())
            if ttl_seconds <= 0:
                raise ValueError("ttl must be positive")

        scoped_name = f"{self._training_run_id}/{name}"
        return self._session._save_weights(
            model_id=self._model_id,
            seq_id=self._next_seq_id(),
            name=scoped_name,
            mode=mode,
            timeout=timeout,
            step=self._step,
            ttl_seconds=ttl_seconds,
            durable=durable,
            **({"immutable": True} if immutable else {}),
            **(
                {"expected_policy_id": expected_policy_id}
                if expected_policy_id is not None
                else {}
            ),
        )

    def load_weights(
        self,
        checkpoint: str | Checkpoint,
        load_optimizer: bool = True,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        *,
        drop_untrainable_modules: bool = False,
    ) -> None:
        """Load weights from a checkpoint.

        Args:
            checkpoint: A ``river://`` path string or a :class:`Checkpoint` object.
                The server's restored step is applied after the load succeeds.
            load_optimizer: Whether to load optimizer state. An imported
                adapter has none; load it with ``load_optimizer=False``.
            timeout: Timeout in seconds.
            drop_untrainable_modules: For an imported adapter, drop modules
                this model's trainer cannot train instead of failing the load.
                :attr:`import_report` lists what was dropped.
        """
        self._load(
            checkpoint,
            load_optimizer=load_optimizer,
            timeout=timeout,
            drop_untrainable_modules=drop_untrainable_modules,
            deadline=None,
        )

    def _load(
        self,
        checkpoint: str | Checkpoint,
        *,
        load_optimizer: bool,
        timeout: float,
        drop_untrainable_modules: bool,
        deadline: float | None,
    ) -> None:
        path = checkpoint.path if isinstance(checkpoint, Checkpoint) else checkpoint
        response = self._session._load_weights(
            model_id=self._model_id,
            seq_id=self._next_seq_id(),
            path=path,
            load_optimizer=load_optimizer,
            timeout=timeout,
            drop_untrainable_modules=drop_untrainable_modules,
            deadline=deadline,
        )
        policy = PolicyVersion.from_proto(response.policy_version)
        if policy is not None:
            self._step = policy.step
        self._import_report = None
        if response.HasField("import_report"):
            report = response.import_report
            self._import_report = ImportReport(
                covered_modules=report.covered_modules,
                newly_trained_modules=report.newly_trained_modules,
                dropped_modules=tuple(report.dropped_modules),
            )

    def import_adapter(
        self,
        adapter_dir: str | os.PathLike[str],
        name: str,
        *,
        ttl: datetime.timedelta | None = None,
        base_model: str | None = None,
        allow_rank_expansion: bool = True,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> Checkpoint:
        """Import a Hugging Face PEFT LoRA adapter as a checkpoint of this run.

        ``adapter_dir`` holds exactly ``adapter_config.json`` and one
        ``adapter_model.safetensors``. The adapter is converted to River's
        layout locally (see :func:`river_client.hf_import.to_river_adapter`;
        ``base_model`` overrides the adapter's ``base_model_name_or_path``)
        and uploaded directly to storage. The checkpoint holds weights only:
        load it with ``load_weights(checkpoint, load_optimizer=False)``. It
        cannot be sampled or deployed itself; sample from the loaded model or
        save it with ``save_weights(mode="inference")``.

        The directory is validated locally first, then the model must
        advertise the ``lora_import_v1`` feature, and only then is the adapter
        converted (needs the ``hf-export`` extra) and uploaded. An adapter
        already in River's layout for this base model uploads unchanged.

        Args:
            adapter_dir: The PEFT adapter directory.
            name: Checkpoint name; the path is ``river://<run>/imports/<name>``.
            ttl: Checkpoint lifetime; the server default is 1 year.
            base_model: Base model whose safetensors headers name the adapter's
                modules. Defaults to the adapter's ``base_model_name_or_path``,
                then this model's base model.
            allow_rank_expansion: See :func:`~river_client.hf_import.to_river_adapter`.
            timeout: Overall budget in seconds, checked between the steps
                (validation, conversion, hashing, upload, RPCs) and raising
                :class:`RiverTimeoutError` once spent. Each network request
                gets the remaining budget as its connect/read timeout, so a
                slowly trickling response can overrun it.
        """
        from river_client import hf_import

        deadline = time.monotonic() + timeout
        ttl_seconds = _import_ttl_seconds(ttl)
        hf_import.check_adapter(adapter_dir)
        if self._full_weight:
            raise RiverError("Adapter import needs a LoRA model, not a full-weight one")
        capabilities = self._server_capabilities(
            timeout=_remaining(deadline, "checking model capabilities")
        )
        _require_lora_import(capabilities, self.base_model)
        with hf_import.prepared_adapter(
            adapter_dir,
            base_model=base_model,
            default_base_model=self.base_model,
            allow_rank_expansion=allow_rank_expansion,
            deadline=deadline,
        ) as prepared:
            return self._upload_adapter(
                prepared.directory, name, ttl_seconds=ttl_seconds, deadline=deadline
            )

    def _upload_adapter(
        self,
        directory: Path,
        name: str,
        *,
        ttl_seconds: int | None,
        deadline: float,
    ) -> Checkpoint:
        from river_client import hf_import

        files = [directory / hf_import.CONFIG_FILE, directory / hf_import.WEIGHTS_FILE]
        manifests = []
        for path in files:
            size, crc, sha256 = _resumable_upload.file_manifest(path, deadline=deadline)
            manifests.append(
                pb2.ImportFileManifest(size_bytes=size, crc32c=crc, sha256=sha256)
            )
        return self._session._import_checkpoint(
            model_id=self._model_id,
            name=name,
            files=files,
            manifests=manifests,
            ttl_seconds=ttl_seconds,
            deadline=deadline,
        )


def _fetch_server_capabilities(
    client: Client,
    *,
    model_name: str | None,
    full_weight: bool | None,
    timeout: float | None,
) -> ServerCapabilities:
    def metadata():
        headers = client._get_metadata()
        if full_weight is not None:
            headers = [
                *headers,
                ("x-river-training-mode", "full_weight" if full_weight else "lora"),
            ]
        return headers

    response = client._rpc(
        lambda: client._get_stub().GetServerCapabilities(
            pb2.GetServerCapabilitiesRequest(model_name=model_name or ""),
            metadata=metadata(),
            timeout=timeout,
        ),
        context="Get capabilities",
    )
    return ServerCapabilities(
        tuple(model.model_name for model in response.supported_models),
        frozenset(response.features),
        {
            model.model_name: frozenset(model.features)
            for model in response.supported_models
        },
    )


def _import_ttl_seconds(ttl: datetime.timedelta | None) -> int | None:
    ttl_seconds = int(ttl.total_seconds()) if ttl is not None else None
    if ttl_seconds is not None and ttl_seconds <= 0:
        raise ValueError("ttl must be positive")
    return ttl_seconds


def _require_lora_import(capabilities: ServerCapabilities, model: str) -> None:
    """Refuse a model that does not advertise lora_import_v1."""
    if "lora_import_v1" not in _model_features(capabilities, model):
        raise RiverError(
            f"Model {model!r} does not support LoRA adapter import "
            "(feature lora_import_v1) on this endpoint."
        )


def _import_refused(error: RiverConnectionError, name: str) -> RiverError | None:
    """A clear error for an import session the server will not continue,
    chained to ``error``; None for other failures."""
    if error.status_code in ("FAILED_PRECONDITION", "NOT_FOUND"):
        refused = RiverError(
            f"The server will not continue checkpoint import {name!r} "
            f"({error.status_code}: {error.details or error.message}). An import "
            "session that expired, was aborted, or whose committed checkpoint "
            "was deleted cannot be resumed; import again under a new name."
        )
        refused.__cause__ = error
        return refused
    return None


def _remaining(deadline: float, what: str) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise RiverTimeoutError(f"Adapter import timed out before {what}")
    return remaining


def _rpc_timeout(deadline: float | None, what: str) -> dict[str, float]:
    """gRPC ``timeout`` for one attempt within ``deadline`` (none without one)."""
    return {} if deadline is None else {"timeout": _remaining(deadline, what)}


def _retry_budget(deadline: float | None, what: str) -> dict[str, float]:
    """``_rpc_with_retry`` budget within ``deadline`` (its default without one)."""
    return {} if deadline is None else {"max_wait_secs": _remaining(deadline, what)}


def _bounded_timeout(timeout: float, deadline: float | None, what: str) -> float:
    return timeout if deadline is None else min(timeout, _remaining(deadline, what))


def _advance_future_poll(polls):
    # StopIteration cannot propagate through an asyncio Future.
    try:
        return False, next(polls)
    except StopIteration as completed:
        return True, completed.value


class Session:
    """A training session with GPU allocation."""

    def __init__(
        self,
        client: Client,
        session_id: str,
        stub: pb2_grpc.RiverServiceStub,
        metadata: list[tuple[str, str]],
        before_poll: Callable[[], None] | None = None,
    ):
        self._client = client
        self._session_id = session_id
        self._stub = stub
        self._metadata = metadata
        self._before_poll = before_poll
        self.capacity_hints = False
        self._capacity = _CapacityMonitor()
        self._heartbeat_thread: threading.Thread | None = None
        self._heartbeat_stop = threading.Event()
        self._heartbeat_state_lock = threading.Lock()
        self._heartbeat_last_success = time.monotonic()
        self._heartbeat_last_error: SessionHeartbeatError | None = None
        self._models: list[Model] = []
        # Kept after models unload so session exit can deliver their metrics.
        self._metric_writers: list[_run_metrics._RunMetrics] = []
        self._model_seq_id = 0
        self._sampling_capability_lock = threading.Lock()
        self._sampling_capability_stub = None
        self._routing_chunk_stub = None
        self._routing_chunk_models: set[str] = set()
        self._image_scope_lock = threading.Lock()
        self._image_scope_used = False
        self._image_scope_closed = False

    @property
    def capacity_status(self) -> tuple[CapacityStatus, ...]:
        """Cached heartbeat observations; empty means no observations are available.

        Entries older than 30 seconds become ``unavailable``. Reading this
        property makes no RPC and is safe from custom progress-display threads.
        """
        return self._capacity.snapshot()

    def _prepare_image_upload(self):
        with self._image_scope_lock:
            if self._image_scope_closed:
                raise RuntimeError("session image scope is closed")
            self._image_scope_used = True

    def upload_image(
        self,
        data: bytes,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        session_scoped: bool = True,
    ) -> ImageHandle:
        """Upload through this session; bytes remain recoverable in the local image cache.

        A session-scoped image is released when this session ends. With
        ``session_scoped=False`` the image outlives the session and any session
        of the same API user may submit it, until it is released or six hours
        pass without a submission. Release it explicitly when done; it counts
        against the user's image quota until then.
        """
        self._prepare_image_upload()
        return self._client._upload_image(
            data,
            self.session_id,
            idempotency_key,
            timeout,
            self._live_stub,
            session_scoped,
        )

    async def upload_image_async(
        self,
        data: bytes,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        session_scoped: bool = True,
    ) -> ImageHandle:
        """Bounded non-blocking :meth:`upload_image`."""

        def upload(stub):
            self._prepare_image_upload()
            return self._client._upload_image(
                data, self.session_id, idempotency_key, timeout, stub, session_scoped
            )

        return await self._client._image_uploads.run(upload)

    def release_image(
        self, image: ImageHandle | None = None, *, idempotency_key: str | None = None
    ) -> None:
        self._client._release_image(
            self.session_id, image, idempotency_key, self._live_stub
        )

    async def release_image_async(
        self, image: ImageHandle | None = None, *, idempotency_key: str | None = None
    ) -> None:
        await self._client._image_uploads.run(
            lambda stub: self._client._release_image(
                self.session_id, image, idempotency_key, stub
            )
        )

    def _close_images(self):
        with self._image_scope_lock:
            self._image_scope_closed = True
            used = self._image_scope_used
        if used:
            self._client._release_image(
                self.session_id, None, None, self._live_stub, close_session=True
            )

    async def restore_images(self, value: Any, *, image_store: ImageStore) -> Any:
        """Re-upload checkpoint references once per content hash and remap every occurrence."""
        handles = {
            image.sha256: image
            for image in image_handles(value)
            if image.session_id != self.session_id
        }
        restored = {}
        for digest, image in handles.items():
            source = (
                image_store
                if (image_store.directory / digest).exists()
                else self._client._local_images
            )
            data = await asyncio.to_thread(source.read, image)
            key = str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL, f"river-image:{self.session_id}:{digest}"
                )
            )
            uploaded = await self.upload_image_async(data, idempotency_key=key)
            if (uploaded.byte_count, uploaded.width, uploaded.height) != (
                image.byte_count,
                image.width,
                image.height,
            ):
                raise ValueError("restored image metadata changed")
            restored[digest] = uploaded
        if not restored:
            # Nothing to remap: a resume's whole saved state is not copied.
            return value
        return map_images(value, lambda image: restored.get(image.sha256, image))

    def _require_latest_snapshot_sampling(self):
        # One negotiation per channel, not an extra RPC for every sampling batch.
        # Engine preflight still fetches capabilities afresh for each run.
        with self._sampling_capability_lock:
            stub = self._live_stub
            if self._sampling_capability_stub is not stub:
                self.get_server_capabilities().require("sampling_latest_snapshot_v1")
                self._sampling_capability_stub = stub

    def _require_routing_chunks(
        self, model: str, read: Callable[[], ServerCapabilities]
    ) -> None:
        """Refuse ``routing_start`` for a model that does not list
        ``routing_chunks_v1``: a server without it drops the field and stores
        the whole sequence, which the caller would mistake for a chunk."""
        # One negotiation per channel and model, as for snapshot sampling.
        with self._sampling_capability_lock:
            stub = self._live_stub
            if self._routing_chunk_stub is not stub:
                self._routing_chunk_stub, self._routing_chunk_models = stub, set()
            if model in self._routing_chunk_models:
                return
            if _ROUTING_CHUNKS_FEATURE not in _model_features(read(), model):
                raise _RoutingChunksUnsupported(
                    f"Model {model!r} does not store routing chunks (feature "
                    f"{_ROUTING_CHUNKS_FEATURE}) on this endpoint; sample "
                    "without routing_start to capture the whole sequence."
                )
            self._routing_chunk_models.add(model)

    def get_server_capabilities(
        self, *, model_name: str | None = None, full_weight: bool | None = None
    ) -> ServerCapabilities:
        """Read protocol support, optionally for one authorized model."""
        return self._client.get_server_capabilities(
            model_name=model_name, full_weight=full_weight
        )

    @property
    def _live_stub(self) -> pb2_grpc.RiverServiceStub:
        """Always returns the current stub (follows channel recreation)."""
        return self._client._get_stub()

    @property
    def _live_metadata(self) -> list[tuple[str, str]]:
        """Always returns current metadata."""
        return self._client._get_metadata()

    @property
    def session_id(self) -> str:
        return self._session_id

    def _set_scheduling_priority(self, priority: int, deadline: float) -> None:
        """Run this new session at the scheduling priority tier ``priority``.

        The server checks it against the cell's tiers and the owner's ceiling.
        It refuses a tier it does not accept, and so does a server with session
        tiers turned off (HTTP 412) or one that predates them (HTTP 404); the
        error says why. ``deadline`` is a ``time.monotonic()`` value.
        """
        path = f"/api/v1/sessions/{self._session_id}/scheduling"
        context = f"Setting session scheduling priority to {priority}"
        try:
            self._client._rest_request(
                "PUT",
                path,
                body={"priority": priority, "expected_revision": 0},
                context=context,
                deadline=deadline,
            )
        except RiverError:
            # A retry after a lost response is refused as a stale revision:
            # the first attempt stored the change. It counts only if the cell
            # applies it: an odd revision stands for the stored priority
            # applied, an even one for the standard tier.
            try:
                current = self._client._rest_request(
                    "GET", path, body=None, context=context, deadline=deadline
                )
            except RiverError:
                current = {}
            allowed = current.get("allowed")
            applied = (
                isinstance(allowed, dict)
                and allowed.get("enabled") is True
                and current.get("priority") == priority
                and isinstance(current.get("revision"), int)
                and current["revision"] % 2 == 1
            )
            if not applied:
                raise

    def _build_heartbeat_error(
        self,
        error: RiverConnectionError | SessionHeartbeatError,
        *,
        message: str,
    ) -> SessionHeartbeatError:
        if isinstance(error, SessionHeartbeatError):
            return error
        return SessionHeartbeatError(
            message,
            status_code=error.status_code,
            details=error.details,
            original_error=error.original_error,
        )

    def _record_heartbeat_success(self) -> None:
        with self._heartbeat_state_lock:
            self._heartbeat_last_success = time.monotonic()
            self._heartbeat_last_error = None

    def _record_heartbeat_failure(self, error: SessionHeartbeatError) -> None:
        with self._heartbeat_state_lock:
            self._heartbeat_last_error = error

    def _heartbeat_rpc(self, *, timeout: float) -> None:
        sequence = self._capacity.begin_heartbeat()
        response = self._client._heartbeat_rpc(
            self._session_id,
            timeout=timeout,
        )
        self._capacity.update(
            response.capacity_status, hints=self.capacity_hints, sequence=sequence
        )

    def _attempt_heartbeat(
        self,
        *,
        timeout: float = _HEARTBEAT_RPC_TIMEOUT_SECS,
        max_attempts: int = _HEARTBEAT_MAX_ATTEMPTS,
    ) -> bool:
        last_error: SessionHeartbeatError | None = None
        backoff = _HEARTBEAT_RETRY_BACKOFF_SECS

        for attempt in range(max_attempts):
            try:
                self._heartbeat_rpc(timeout=timeout)
                self._record_heartbeat_success()
                return True
            except (RiverConnectionError, SessionHeartbeatError) as error:
                last_error = self._build_heartbeat_error(
                    error,
                    message="Session heartbeat failed",
                )

            if attempt + 1 == max_attempts:
                break
            if self._heartbeat_stop.wait(backoff):
                return False
            backoff = min(backoff * 2, timeout)

        if last_error is not None:
            self._record_heartbeat_failure(last_error)
        return False

    def _check_heartbeat_health(self, *, request_id: str | None = None) -> None:
        with self._heartbeat_state_lock:
            last_success = self._heartbeat_last_success
            last_error = self._heartbeat_last_error

        if last_error is None:
            return

        silence_secs = time.monotonic() - last_success

        # Transport-level heartbeat failures (the service is briefly unreachable,
        # e.g. during a rollout) get a much longer tolerance window than true
        # session rejections — a rejected heartbeat means the server is up and
        # it has explicitly lost our session, which cannot be recovered.
        tolerance = (
            _HEARTBEAT_UNHEALTHY_AFTER_TRANSPORT_SECS
            if last_error.status_code in _TRANSIENT_GRPC_STATUS_CODES
            else _HEARTBEAT_UNHEALTHY_AFTER_SECS
        )
        if silence_secs < tolerance:
            return

        request_context = f" while waiting for {request_id}" if request_id else ""
        raise SessionHeartbeatError(
            f"Session heartbeat lost{request_context} after {silence_secs:.1f}s",
            status_code=last_error.status_code,
            details=last_error.details or str(last_error),
            original_error=last_error.original_error or last_error,
        )

    def _start_heartbeat(self, interval: float = _HEARTBEAT_INTERVAL_SECS) -> None:
        """Start background heartbeat thread."""

        def heartbeat_loop() -> None:
            next_heartbeat = time.monotonic() + interval

            while True:
                now = time.monotonic()
                wait_time = max(0, next_heartbeat - now)

                if self._heartbeat_stop.wait(wait_time):
                    break

                next_heartbeat = time.monotonic() + interval

                self._attempt_heartbeat()

        self._heartbeat_thread = threading.Thread(target=heartbeat_loop, daemon=True)
        self._heartbeat_thread.start()

    def _stop_heartbeat(self) -> None:
        """Stop background heartbeat thread."""
        self._heartbeat_stop.set()
        heartbeat = self._heartbeat_thread
        if heartbeat is None or heartbeat.ident is None:
            return
        heartbeat.join(timeout=_HEARTBEAT_RPC_TIMEOUT_SECS + 1.0)
        if heartbeat.is_alive():
            raise SessionHeartbeatError(
                "Session heartbeat did not stop before cleanup completed"
            )

    def _drain_metrics(self) -> None:
        """Deliver metrics this session's models buffered; never raises."""
        _run_metrics.drain(list(self._metric_writers))

    def _unload_all_models(self) -> None:
        """Unload all models created in this session."""
        cleanup_errors: list[BaseException] = []
        for model in self._models:
            try:
                req = pb2.UnloadModelRequest(model_id=model.model_id)
                response = self._client._rpc(
                    lambda: self._live_stub.UnloadModel(
                        req, metadata=self._live_metadata
                    ),
                    context="Unloading model",
                )
                self._wait_for_future(
                    response.request_id,
                    timeout=_DEFAULT_TIMEOUT_SECS,
                    model_id=model.model_id,
                )
            except BaseException as error:
                cleanup_errors.append(error)
        self._models.clear()
        if cleanup_errors:
            first = cleanup_errors[0]
            for error in cleanup_errors[1:]:
                first.add_note(
                    f"River model unload also failed: {type(error).__name__}: {error}"
                )
            raise first

    def attest_training_data(
        self,
        artifacts: list[TrainingDataArtifact],
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> TrainingDataAttestation:
        """Ask the API to hash source artifacts and retain their manifest.

        The source bytes are discarded by the API after hashing. Pass the
        result to :meth:`create_model` to make the server fail closed before
        every forward/backward request if that manifest disappears or no longer
        belongs to the model's session.
        """
        proto_artifacts: list[pb2.TrainingDataArtifact] = []
        for artifact in artifacts:
            if not isinstance(artifact, TrainingDataArtifact):
                raise TypeError("artifacts must contain TrainingDataArtifact values")
            if not isinstance(artifact.content, bytes):
                raise TypeError("TrainingDataArtifact.content must be bytes")
            proto_artifacts.append(
                pb2.TrainingDataArtifact(
                    name=artifact.name,
                    expected_sha256=artifact.expected_sha256,
                    content=artifact.content,
                )
            )

        response = self._client._rpc_with_retry(
            lambda: self._live_stub.CreateTrainingDataAttestation(
                pb2.CreateTrainingDataAttestationRequest(
                    session_id=self._session_id,
                    artifacts=proto_artifacts,
                ),
                metadata=self._live_metadata,
                timeout=timeout,
            ),
            context="Creating training-data attestation",
            heartbeat_check=self._check_heartbeat_health,
        )
        return TrainingDataAttestation(
            training_data_attestation_id=response.training_data_attestation_id,
            artifacts=[
                AttestedTrainingDataArtifact(
                    name=artifact.name,
                    sha256=artifact.sha256,
                    size_bytes=artifact.size_bytes,
                )
                for artifact in response.artifacts
            ],
        )

    def _get_info(self, model_id: str) -> pb2.GetInfoResponse:
        return self._client._rpc_with_retry(
            lambda: self._live_stub.GetInfo(
                pb2.GetInfoRequest(model_id=model_id),
                metadata=self._live_metadata,
            ),
            context="Reading model info",
            heartbeat_check=self._check_heartbeat_health,
        )

    def create_model(
        self,
        base_model: str,
        lora: LoraConfig | None = None,
        tokenizer: str | Any | None = None,
        checkpoint: str | Checkpoint | None = None,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        training_data_attestation: TrainingDataAttestation | str | None = None,
        *,
        full_weight: bool = False,
        train_router: bool = False,
    ) -> Model:
        """Create a new model for training.

        Args:
            base_model: Base model name (e.g., "Qwen/Qwen3.6-35B-A3B-FP8").
                Use the actual model name for full-weight training too;
                full_weight selects the trainer internally.
            lora: LoRA configuration. Mutually exclusive with full_weight.
            full_weight: Train a supported model's backbone and experts on a
                dedicated full-weight pool. Configure AdamW through optim_step;
                checkpoints include optimizer state. Only an RL model (feature
                ``full_weight_rl_v1``) can sample: its run owns a sampler that
                ``save_weights(mode="publish")`` refreshes.
            train_router: Train MoE router weights along with the backbone.
                Requires full_weight=True; defaults to frozen routers.
            tokenizer: Tokenizer name or an already-loaded tokenizer object.
                Defaults to base_model; a full-weight model defaults to the
                tokenizer the server names for it.
            checkpoint: Optional checkpoint to load after creation. Can be a
                ``river://`` path string or a :class:`Checkpoint` object.
                If a ``Checkpoint`` is passed, its step is restored and
                ``load_optimizer`` is set automatically based on checkpoint type.
            timeout: Timeout in seconds
            training_data_attestation: Optional server-verified source-artifact
                manifest. When supplied, the API rejects forward/backward
                requests if its manifest is missing or no longer belongs to
                this session.

        Returns:
            Model object for training
        """
        return self._create_model(
            base_model,
            lora,
            tokenizer,
            checkpoint,
            timeout,
            training_data_attestation,
            full_weight=full_weight,
            train_router=train_router,
            deadline=None,
        )

    def _create_model(
        self,
        base_model: str,
        lora: LoraConfig | None = None,
        tokenizer: str | Any | None = None,
        checkpoint: str | Checkpoint | None = None,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        training_data_attestation: TrainingDataAttestation | str | None = None,
        *,
        full_weight: bool = False,
        train_router: bool = False,
        deadline: float | None = None,
    ) -> Model:
        if (lora is not None) == full_weight:
            raise ValueError("select exactly one of lora or full_weight=True")

        if train_router and not full_weight:
            raise ValueError("train_router requires full_weight=True")
        if not isinstance(train_router, bool):
            raise TypeError("train_router must be a boolean")

        self._model_seq_id += 1

        # Build request
        req = pb2.CreateModelRequest(
            session_id=self._session_id,
            model_seq_id=self._model_seq_id,
            base_model=base_model,
            full_weight=full_weight,
            train_router=train_router,
        )

        if isinstance(training_data_attestation, TrainingDataAttestation):
            req.training_data_attestation_id = (
                training_data_attestation.training_data_attestation_id
            )
        elif isinstance(training_data_attestation, str):
            req.training_data_attestation_id = training_data_attestation
        elif training_data_attestation is not None:
            raise TypeError(
                "training_data_attestation must be a TrainingDataAttestation, str, or None"
            )

        if lora is not None:
            req.lora_config.CopyFrom(
                pb2.LoraConfig(
                    rank=lora.rank,
                    train_attn=lora.train_attn,
                    train_mlp=lora.train_mlp,
                    train_unembed=lora.train_unembed,
                )
            )
            if lora.seed is not None:
                req.lora_config.seed = lora.seed
            if lora.alpha is not None:
                req.lora_config.alpha = lora.alpha

        # Send request and wait for result
        response = self._client._rpc_with_retry(
            lambda: self._live_stub.CreateModel(
                req,
                metadata=[
                    *self._live_metadata,
                    ("x-river-training-mode", "full_weight" if full_weight else "lora"),
                ],
                **_rpc_timeout(deadline, "creating the model"),
            ),
            context="Creating model",
            heartbeat_check=self._check_heartbeat_health,
            **_retry_budget(deadline, "creating the model"),
        )
        result = self._wait_for_future(
            response.request_id,
            timeout=_bounded_timeout(timeout, deadline, "creating the model"),
        )

        if result.WhichOneof("response") != "create_model":
            raise RiverError(
                f"Unexpected response type: {result.WhichOneof('response')}"
            )

        create_model_result = result.create_model

        if full_weight:
            # The server separates model identity from deployment routing.
            # Resolve legacy aliases even when the tokenizer was explicit.
            # Older servers may still return their legacy key; keep accepting
            # that identity until those servers and saved sessions retire.
            info = self._get_info(create_model_result.model_id)
            base_model = info.model_data.model_name or info.model_name or base_model
            if tokenizer is None:
                tokenizer = info.model_data.tokenizer_id
        if deadline is not None:
            # The loader takes no timeout: refuse once the budget is spent.
            _remaining(deadline, "loading the tokenizer")
        tok = load_tokenizer(tokenizer, base_model=base_model)
        if deadline is not None:
            _remaining(deadline, "using the loaded tokenizer")

        model = Model(
            session=self,
            model_id=create_model_result.model_id,
            training_run_id=create_model_result.training_run_id,
            base_model=base_model,
            tokenizer=tok,
            full_weight=full_weight,
        )
        model._requested_base_model = req.base_model
        self._models.append(model)

        # Load checkpoint if provided
        if checkpoint is not None:
            if isinstance(checkpoint, Checkpoint):
                load_optimizer = checkpoint.checkpoint_type == "training"
                model.load_weights(
                    checkpoint, load_optimizer=load_optimizer, timeout=timeout
                )
            else:
                # String path: default to loading optimizer
                model.load_weights(checkpoint, load_optimizer=True, timeout=timeout)

        return model

    def create_model_from_adapter(
        self,
        base_model: str,
        adapter_dir: str | os.PathLike[str],
        *,
        drop_untrainable_modules: bool = False,
        allow_rank_expansion: bool = True,
        name: str | None = None,
        tokenizer: str | Any | None = None,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        **create_kwargs: Any,
    ) -> Model:
        """Create a LoRA model that continues training a Hugging Face PEFT adapter.

        Validates the adapter directory locally, checks that ``base_model``
        supports adapter import (feature ``lora_import_v1``), converts the
        adapter locally, creates a model
        with the adapter's rank and alpha (and the attention, MLP and
        unembedding categories it covers), imports it with
        :meth:`Model.import_adapter`, and loads it without optimizer state:
        training starts at step 0 with a fresh optimizer.

        Modules the trainer cannot train fail the load unless
        ``drop_untrainable_modules=True``; dropped modules are then listed in
        :attr:`Model.import_report` and a warning. Other arguments are those of
        :meth:`create_model` and :meth:`Model.import_adapter`; ``name``
        defaults to ``"adapter"``.

        ``timeout`` is an overall budget in seconds for the whole call,
        checked between steps; :class:`RiverTimeoutError` is raised once it is
        spent. Each network request gets the remaining budget as its
        connect/read timeout, so a slowly trickling response can overrun it.
        Loading the tokenizer is synchronous and may exceed the budget; expiry
        is checked right after it. Pass an already-loaded ``tokenizer`` to
        avoid that delay.
        """
        from river_client import hf_import

        deadline = time.monotonic() + timeout
        for option in ("lora", "full_weight", "checkpoint", "train_router"):
            if option in create_kwargs:
                raise TypeError(f"create_model_from_adapter does not accept {option}")
        hf_import.check_adapter(adapter_dir)
        capabilities = self._client._get_server_capabilities(
            model_name=base_model,
            full_weight=False,
            timeout=_remaining(deadline, "checking model capabilities"),
        )
        _require_lora_import(capabilities, base_model)
        with hf_import.prepared_adapter(
            adapter_dir,
            default_base_model=base_model,
            allow_rank_expansion=allow_rank_expansion,
            deadline=deadline,
        ) as prepared:
            model = self._create_model(
                base_model,
                prepared.summary.lora_config,
                tokenizer,
                timeout=timeout,
                deadline=deadline,
                **create_kwargs,
            )
            checkpoint = model._upload_adapter(
                prepared.directory,
                name or "adapter",
                ttl_seconds=None,
                deadline=deadline,
            )
        model._load(
            checkpoint,
            load_optimizer=False,
            timeout=timeout,
            drop_untrainable_modules=drop_untrainable_modules,
            deadline=deadline,
        )
        report = model.import_report
        if report is not None and report.dropped_modules:
            shown = ", ".join(report.dropped_modules[:10])
            more = len(report.dropped_modules) - 10
            warnings.warn(
                f"Dropped {len(report.dropped_modules)} adapter modules this "
                f"trainer cannot train: {shown}"
                + (f" and {more} more (see model.import_report)" if more > 0 else ""),
                stacklevel=2,
            )
        return model

    def sample(
        self,
        prompts: str | list[str] | None = None,
        *,
        base_model: str,
        checkpoint: str | Checkpoint | None = None,
        num_samples: int = 1,
        max_tokens: int = 256,
        temperature: float = 1.0,
        top_p: float = 1.0,
        top_k: int = -1,
        stop: list[str] | None = None,
        seed: int | None = None,
        seeds: list[int] | None = None,
        return_prompt_logprobs: bool = False,
        return_prompt_token_ids: bool = False,
        logprobs: int | None = None,
        return_sampling_log_mass: bool = False,
        return_expert_routing: bool = False,
        routing_start: RoutingStart | Sequence[RoutingStart] = None,
        routing_key: str | Sequence[str | None] | None = None,
        images: list[Image] | list[list[Image]] | None = None,
        prompt_token_ids: list[int] | list[list[int]] | None = None,
        model_input: list[dict] | list[list[dict]] | None = None,
        tokenizer: Any | None = None,
        metrics_type: str = "",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> list[list[Sample]]:
        """Sample from a base model or checkpoint.

        With ``checkpoint``, the server samples the saved weights. LoRA
        checkpoints load an adapter; full-weight checkpoints use an on-demand
        sampler that stays pinned to that export while training continues.

        Args:
            prompts: Single prompt string or list of prompts.
                Mutually exclusive with ``prompt_token_ids``.
            base_model: Base model name
                (e.g. ``"Qwen/Qwen3.6-35B-A3B-FP8"``).
            checkpoint: Optional ``river://`` path or :class:`Checkpoint` object.
                If provided, samples from that checkpoint's saved weights.
            num_samples: Number of independent samples per prompt.
            max_tokens: Maximum tokens to generate per sample.
            temperature: Sampling temperature.
            top_p: Nucleus sampling threshold.
            top_k: Top-k sampling (-1 = disabled).
            stop: Stop sequences.
            seed: Random seed (varied per sample automatically).
            seeds: Exact per-prompt/sample seeds, mutually exclusive with seed.
            return_prompt_logprobs: Whether to return prompt token logprobs.
            return_prompt_token_ids: Return the sampler's prompt token IDs.
                See :meth:`Model.sample` for details.
            logprobs: If set to ``K > 0``, request the top-K alternative
                logprobs at each position. Off by default — enabling it
                roughly halves server throughput.
            return_sampling_log_mass: Also return ``Sample.sampling_log_masses``:
                per output token, the log of the tempered probability mass in
                the top-k/top-p set it was drawn from, so
                ``exp(logprob - log_mass)`` is its sampled probability.
            images: Optional raw image bytes for multimodal sampling.
                See :meth:`Model.sample` for the per-prompt vs.
                broadcast semantics.
            prompt_token_ids: Pre-tokenized prompt(s); mutually exclusive
                with ``prompts``. See :meth:`Model.sample` for details.
            model_input: Training-style chunk list(s); mutually exclusive
                with ``prompts`` / ``prompt_token_ids`` / ``images``.
                See :meth:`Model.sample` for details.
            tokenizer: Optional already-loaded tokenizer. Passing this avoids
                repeated Hugging Face cache/network resolution in tight loops.
            metrics_type: Opaque server-interpreted token enabling extra
                scalar metrics on the response. Unrecognized values are
                silently ignored; when recognized, per-result metrics
                appear on ``Sample.metrics``.
            timeout: Timeout in seconds.

        Returns:
            ``list[list[Sample]]`` — outer list is per-prompt,
            inner list is per-sample.
        """
        return self.submit_sample(
            prompts,
            base_model=base_model,
            checkpoint=checkpoint,
            num_samples=num_samples,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            stop=stop,
            seed=seed,
            seeds=seeds,
            return_prompt_logprobs=return_prompt_logprobs,
            return_prompt_token_ids=return_prompt_token_ids,
            logprobs=logprobs,
            return_sampling_log_mass=return_sampling_log_mass,
            return_expert_routing=return_expert_routing,
            routing_start=routing_start,
            routing_key=routing_key,
            images=images,
            prompt_token_ids=prompt_token_ids,
            model_input=model_input,
            tokenizer=tokenizer,
            metrics_type=metrics_type,
            timeout=timeout,
        ).result()

    def submit_sampling_batch(
        self,
        prompts: str | list[str] | None = None,
        *,
        base_model: str,
        checkpoint: str | Checkpoint | None = None,
        num_samples: int = 1,
        max_tokens: int = 256,
        temperature: float = 1.0,
        top_p: float = 1.0,
        top_k: int = -1,
        stop: list[str] | None = None,
        seed: int | None = None,
        seeds: list[int] | None = None,
        return_prompt_logprobs: bool = False,
        return_prompt_token_ids: bool = False,
        logprobs: int | None = None,
        return_sampling_log_mass: bool = False,
        return_expert_routing: bool = False,
        routing_start: RoutingStart | Sequence[RoutingStart] = None,
        routing_key: str | Sequence[str | None] | None = None,
        images: list[Image] | list[list[Image]] | None = None,
        prompt_token_ids: list[int] | list[list[int]] | None = None,
        model_input: list[dict] | list[list[dict]] | None = None,
        tokenizer: Any | None = None,
        idempotency_key: str | None = None,
        metrics_type: str = "",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> PendingSamplingBatch:
        """Submit up to 128 independent samples in one RPC.

        Uses the new sampling transport; requires server support. Consume
        ``pending.as_completed()`` to receive individual successes/failures.
        Other arguments match ``sample``. Existing ``submit_sample`` retains
        its whole-batch future behavior.
        """
        return _submit_independent_samples(
            self,
            prompts,
            base_model=base_model,
            checkpoint=checkpoint,
            num_samples=num_samples,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            stop=stop,
            seed=seed,
            seeds=seeds,
            return_prompt_logprobs=return_prompt_logprobs,
            return_prompt_token_ids=return_prompt_token_ids,
            logprobs=logprobs,
            return_sampling_log_mass=return_sampling_log_mass,
            return_expert_routing=return_expert_routing,
            routing_start=routing_start,
            routing_key=routing_key,
            images=images,
            prompt_token_ids=prompt_token_ids,
            model_input=model_input,
            tokenizer=tokenizer,
            idempotency_key=idempotency_key,
            metrics_type=metrics_type,
            timeout=timeout,
        )

    def submit_sample(
        self,
        prompts: str | list[str] | None = None,
        *,
        base_model: str,
        checkpoint: str | Checkpoint | None = None,
        num_samples: int = 1,
        max_tokens: int = 256,
        temperature: float = 1.0,
        top_p: float = 1.0,
        top_k: int = -1,
        stop: list[str] | None = None,
        seed: int | None = None,
        seeds: list[int] | None = None,
        return_prompt_logprobs: bool = False,
        return_prompt_token_ids: bool = False,
        logprobs: int | None = None,
        return_sampling_log_mass: bool = False,
        return_expert_routing: bool = False,
        routing_start: RoutingStart | Sequence[RoutingStart] = None,
        routing_key: str | Sequence[str | None] | None = None,
        images: list[Image] | list[list[Image]] | None = None,
        prompt_token_ids: list[int] | list[list[int]] | None = None,
        model_input: list[dict] | list[list[dict]] | None = None,
        tokenizer: Any | None = None,
        metrics_type: str = "",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> PendingSample:
        """Submit sampling from a base model or checkpoint without waiting.

        See :meth:`Session.sample` for the full kwarg reference.
        """
        operation_started_at = time.monotonic()
        tokenizer = load_tokenizer(tokenizer, base_model=base_model)
        prompts, prompt_token_ids, images = _resolve_model_input(
            model_input,
            prompts=prompts,
            prompt_token_ids=prompt_token_ids,
            images=images,
            tokenizer=tokenizer,
        )
        checkpoint_path: str | None = None
        checkpoint_step: int = 0
        if checkpoint is not None:
            if isinstance(checkpoint, Checkpoint):
                checkpoint_path = checkpoint.path
                checkpoint_step = checkpoint.step
            else:
                checkpoint_path = checkpoint

        prompt_list, prompt_dicts = _build_sample_prompt_dicts(
            prompts,
            num_samples=num_samples,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            stop=stop,
            seed=seed,
            seeds=seeds,
            return_prompt_logprobs=return_prompt_logprobs,
            return_prompt_token_ids=return_prompt_token_ids,
            logprobs=logprobs,
            return_sampling_log_mass=return_sampling_log_mass,
            return_expert_routing=return_expert_routing,
            routing_start=routing_start,
            routing_key=routing_key,
            images=images,
            prompt_token_ids=prompt_token_ids,
        )

        submit_timeout = timeout - (time.monotonic() - operation_started_at)
        if submit_timeout <= 0:
            raise RiverTimeoutError(
                f"Sampling timed out after {timeout}s before submission"
            )
        if _routing_starts(prompt_dicts) is not None:
            self._require_routing_chunks(
                base_model,
                partial(
                    self._client._get_server_capabilities,
                    model_name=base_model,
                    full_weight=None,
                    timeout=submit_timeout,
                ),
            )
        if checkpoint_path is not None:
            request_id = self._submit_sample_from_checkpoint(
                checkpoint_path=checkpoint_path,
                base_model=base_model,
                prompts=prompt_dicts,
                metrics_type=metrics_type,
                timeout=submit_timeout,
            )
        else:
            request_id = self._submit_generate_from_base_model(
                base_model=base_model,
                prompts=prompt_dicts,
                metrics_type=metrics_type,
                timeout=submit_timeout,
            )

        def parse_result(response: pb2.InferenceResponse) -> list[list[Sample]]:
            return _group_sample_dicts(
                self._inference_to_dicts(response),
                num_prompts=len(prompt_list),
                num_samples=num_samples,
                tokenizer=tokenizer,
                max_tokens=max_tokens,
                model_step=checkpoint_step,
                request_id=request_id,
                return_prompt_logprobs=return_prompt_logprobs,
                return_prompt_token_ids=(
                    return_prompt_logprobs or return_prompt_token_ids
                ),
                return_sampling_log_mass=return_sampling_log_mass,
                submitted_prompt_token_ids=_routing_prompt_token_ids(
                    prompt_dicts, return_expert_routing
                ),
                routing_starts=_routing_starts(prompt_dicts),
            )

        remaining_timeout = timeout - (time.monotonic() - operation_started_at)
        if remaining_timeout <= 0:
            raise RiverTimeoutError(
                f"Operation {request_id} timed out after {timeout}s",
                request_id=request_id,
            )
        return PendingSample(
            request_id=request_id,
            _session=self,
            _timeout=remaining_timeout,
            _poll_interval=_SAMPLE_POLL_INTERVAL_SECS,
            _parse_result=parse_result,
        )

    # --- Internal methods ---

    def _wait_for_future(
        self,
        request_id: str,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        poll_interval: float = 0.1,
        *,
        model_id: str | None = None,
        retry_connection_errors: bool = True,
        before_poll: Callable[[], None] | None = None,
    ) -> pb2.RetrieveFutureResponse:
        """Block until an operation completes, using the shared polling state."""
        polls = self._future_polls(
            request_id,
            timeout,
            poll_interval,
            model_id=model_id,
            retry_connection_errors=retry_connection_errors,
            before_poll=before_poll,
        )
        while True:
            done, value = _advance_future_poll(polls)
            if done:
                return value
            time.sleep(value)

    async def _wait_for_future_async(
        self,
        request_id: str,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        poll_interval: float = 0.1,
        *,
        model_id: str | None = None,
        retry_connection_errors: bool = True,
        before_poll: Callable[[], None] | None = None,
        executor: concurrent.futures.Executor | None = None,
    ) -> pb2.RetrieveFutureResponse:
        """Wait without occupying a worker between completion polls."""
        polls = self._future_polls(
            request_id,
            timeout,
            poll_interval,
            model_id=model_id,
            retry_connection_errors=retry_connection_errors,
            before_poll=before_poll,
            deadline=time.monotonic() + timeout,
        )
        loop = asyncio.get_running_loop()
        while True:
            done, value = await loop.run_in_executor(
                executor, _advance_future_poll, polls
            )
            if done:
                return value
            await asyncio.sleep(value)

    def _future_polls(
        self,
        request_id: str,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        poll_interval: float = 0.1,
        *,
        model_id: str | None = None,
        retry_connection_errors: bool = True,
        before_poll: Callable[[], None] | None = None,
        deadline: float | None = None,
    ) -> Generator[float, None, pb2.RetrieveFutureResponse]:
        """Advance blocking RPCs, yielding only the delay until the next poll.

        Both wait adapters use this state machine for retries and liveness checks.
        The generator returns the completed response through StopIteration.
        """
        if deadline is None:
            deadline = time.monotonic() + timeout
        poll_retry_sleep = _POLL_RETRY_INITIAL_SLEEP_SECS
        poll_retries = 0

        while True:
            self._check_heartbeat_health(request_id=request_id)

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RiverTimeoutError(
                    f"Operation {request_id} timed out after {timeout}s",
                    request_id=request_id,
                )

            req = pb2.RetrieveFutureRequest(request_id=request_id)
            if model_id is not None:
                req.model_id = model_id
            poll_guard = before_poll or self._before_poll
            if poll_guard is not None:
                poll_guard()
            try:
                response = self._client._rpc(
                    lambda: self._live_stub.RetrieveFuture(
                        req,
                        metadata=self._live_metadata,
                        timeout=remaining,
                    ),
                    context="Retrieving operation result",
                )
            except RiverConnectionError as error:
                if not retry_connection_errors:
                    raise
                # Terminal errors never clear by retrying (auth / identity /
                # argument / state) — surface them immediately.
                if error.status_code in _POLL_TERMINAL_STATUS_CODES:
                    raise
                # UNAVAILABLE / DEADLINE_EXCEEDED: the request is still in flight
                # server-side (server rolling / overloaded), so wait it out with
                # no consecutive cap. Everything else (INTERNAL/UNKNOWN/ABORTED/
                # RESOURCE_EXHAUSTED, incl. HTTP/2 stream resets) is also retried —
                # the poll is idempotent — but bounded, so a deterministically
                # failing response surfaces instead of hanging until the timeout.
                if not _is_transient_connection_error(error):
                    poll_retries += 1
                    if poll_retries > _POLL_MAX_RETRIES:
                        raise
                yield min(poll_retry_sleep, max(0.0, deadline - time.monotonic()))
                poll_retry_sleep = min(poll_retry_sleep * 2, _POLL_RETRY_MAX_SLEEP_SECS)
                continue
            poll_retry_sleep = _POLL_RETRY_INITIAL_SLEEP_SECS
            poll_retries = 0

            response_type = response.WhichOneof("response")

            if response_type == "try_again":
                yield min(poll_interval, max(0.0, deadline - time.monotonic()))
                continue
            if response_type == "failed":
                error = response.failed
                raise failed_operation_error(error.error_category, error.message)

            return response

    @staticmethod
    def _parse_logprobs(fb_result) -> list | None:
        """Parse per-sample logprobs from a ForwardBackwardOutput proto.

        The logprobs are stored as Nested-encoded bytes in loss_fn_outputs["logprobs"].
        Returns a list of numpy arrays (one per sample in the batch), or None
        if logprobs are not present.
        """
        if "logprobs" not in fb_result.loss_fn_outputs:
            return None

        logprobs_tensor = fb_result.loss_fn_outputs["logprobs"]
        if not logprobs_tensor.data:
            return None

        try:
            decoded = _nested_from_bytes(logprobs_tensor.data)

            # Normalize to list of 1D arrays for consistent interface
            if isinstance(decoded, np.ndarray):
                if decoded.ndim == 2:
                    return [decoded[i] for i in range(decoded.shape[0])]
                return [decoded]

            if isinstance(decoded, list):
                return decoded

            return None
        except Exception:
            return None

    @staticmethod
    def _forward_backward_result(raw: pb2.RetrieveFutureResponse) -> ForwardResult:
        """Parse a resolved forward / forward-backward future."""
        if raw.WhichOneof("response") != "forward_backward":
            raise RiverError(f"Unexpected response type: {raw.WhichOneof('response')}")
        fb_result = raw.forward_backward
        return ForwardResult(
            metrics=dict(fb_result.metrics),
            logprobs=Session._parse_logprobs(fb_result),
        )

    @staticmethod
    def _optim_step_result(raw: pb2.RetrieveFutureResponse) -> OptimStepResult:
        """Parse a resolved optimizer-step future."""
        if raw.WhichOneof("response") != "optim_step":
            raise RiverError(f"Unexpected response type: {raw.WhichOneof('response')}")
        return OptimStepResult(
            metrics=dict(raw.optim_step.metrics),
            policy_version=PolicyVersion.from_proto(raw.optim_step.policy_version),
        )

    def _encode_datum(self, sample: dict) -> pb2.Datum:
        """Encode a training sample to Datum protobuf.

        Two wire forms are supported:

        * **Flat / text-only** — sample has ``input_ids`` (and usually
          ``weights``/``attention_mask``); every value is numpy-ified
          before Nested encoding. This is the historical contract used
          by ``forward_backward(loss_fn=...)`` for text samples.

        * **Chunked / multimodal** — sample has ``model_input``
          (a list of chunk dicts with ``{"type": "text"|"image", ...}``)
          plus ``weights``. Image bytes ride through as ``uint8``
          arrays since the Nested codec lacks a native ``bytes`` type;
          the worker materializes chunks back into ``input_ids`` +
          ``pixel_values`` server-side.

        Additional fields (``target_tokens``, ``old_logprobs``,
        ``advantages`` for RL losses) are passed through in both
        forms.
        """
        return pb2.Datum(data=_nested_to_bytes(_wire_datum(sample)))

    def _encode_flat_datum(self, sample: dict) -> pb2.Datum:
        return pb2.Datum(data=_nested_to_bytes(_flat_wire_datum(sample)))

    def _encode_chunked_datum(self, sample: dict) -> pb2.Datum:
        return pb2.Datum(data=_nested_to_bytes(_chunked_wire_datum(sample)))

    def _forward(
        self,
        model_id: str,
        seq_id: int,
        data: list[dict],
        loss_fn: str,
        loss_config: dict[str, float],
        timeout: float,
        expected_policy_id: str | None = None,
    ) -> ForwardResult:
        """Execute forward pass."""
        if not self._models:
            raise RiverError("No models created in session")

        req = pb2.ForwardRequest(
            model_id=model_id,
            seq_id=seq_id,
            expected_policy_id=expected_policy_id,
            forward_input=pb2.ForwardBackwardInput(
                data=[self._encode_datum(d) for d in data],
                loss_fn=loss_fn,
                loss_fn_config=loss_config,
            ),
        )

        response = self._client._rpc_with_retry(
            lambda: self._live_stub.Forward(req, metadata=self._live_metadata),
            context="Forward pass",
            heartbeat_check=self._check_heartbeat_health,
        )
        result = self._wait_for_future(
            response.request_id,
            timeout=timeout,
            model_id=model_id,
        )
        return self._forward_backward_result(result)

    def _submit_forward_backward(
        self,
        model_id: str,
        seq_id: int,
        data: list[dict],
        loss_fn: str,
        loss_config: dict[str, float],
        *,
        timeout: float | None = None,
        gradient_accumulation: bool = False,
        init_gradients: bool = True,
        compute_expert_flip_metric: bool = False,
        force_routing_replay: bool = False,
    ) -> str:
        """Fire forward+backward RPC without waiting. Returns request_id."""
        request = self._build_forward_backward_request(
            model_id=model_id,
            seq_id=seq_id,
            loss_fn=loss_fn,
            loss_config=loss_config,
            gradient_accumulation=gradient_accumulation,
            init_gradients=init_gradients,
            compute_expert_flip_metric=compute_expert_flip_metric,
            force_routing_replay=force_routing_replay,
        )
        plan = self._plan_forward_backward_request(request, data)
        if plan.needs_sub_batches:
            raise RiverError(
                "forward_backward batch exceeds the 1 GiB upload limit or the "
                "resolved request limit; use "
                "Model.forward_backward() so the client can submit accumulated "
                "sub-batches sequentially"
            )
        piece = self._single_forward_backward_chunk(request, data, plan)
        return self._submit_forward_backward_request(
            _sendable(piece), request_size=piece.size, timeout=timeout
        )

    def _build_forward_backward_request(
        self,
        *,
        model_id: str,
        seq_id: int,
        loss_fn: str,
        loss_config: dict[str, float],
        gradient_accumulation: bool,
        init_gradients: bool,
        compute_expert_flip_metric: bool,
        force_routing_replay: bool,
    ) -> pb2.ForwardBackwardRequest:
        """Build a forward/backward request header without datum payloads."""
        _require_ids_only_routing_replay(force_routing_replay)
        if not self._models:
            raise RiverError("No models created in session")

        fb_kwargs: dict = dict(
            loss_fn=loss_fn,
            loss_fn_config=loss_config,
            gradient_accumulation=gradient_accumulation,
            init_gradients=init_gradients,
        )
        # Routing-override / flip-metric flags ride on ForwardBackwardInput
        # (proto fields 8 & 7). Only include when set so a default request
        # stays clean. The wire field remains a string for protocol stability;
        # this client exposes a boolean and sends the only supported replay
        # mode, ``"ids"``, when enabled.
        if force_routing_replay:
            fb_kwargs["force_routing_replay"] = "ids"
        if compute_expert_flip_metric:
            fb_kwargs["compute_expert_flip_metric"] = True

        return pb2.ForwardBackwardRequest(
            model_id=model_id,
            seq_id=seq_id,
            forward_backward_input=pb2.ForwardBackwardInput(**fb_kwargs),
        )

    def _plan_forward_backward_request(
        self,
        request: pb2.ForwardBackwardRequest,
        data: list[dict],
    ) -> _ForwardBackwardRequestPlan:
        """Measure raw samples' wire sizes without encoding them.

        Each datum is encoded once, when its sub-batch is sent, so memory stays
        bounded by the raw batch plus one sub-batch.
        """
        if isinstance(data, _native_request.NativeData):
            measured = (
                _measured_field(size, index, handles)
                for index, (size, handles) in enumerate(
                    zip(data.field_sizes(), data.handles, strict=True)
                )
            )
        else:
            measured = (
                _measure_datum(datum, index) for index, datum in enumerate(data)
            )
        return _forward_backward_request_plan(request, measured)

    def _single_forward_backward_chunk(
        self,
        request: pb2.ForwardBackwardRequest,
        data: Sequence[dict],
        plan: _ForwardBackwardRequestPlan,
    ) -> _ForwardBackwardPiece:
        """Build the one expected chunk and verify planning did not split it."""
        chunks = self._iter_forward_backward_sub_batches(request, data, plan)
        chunk, _ = next(chunks)
        if next(chunks, None) is not None:
            raise RiverError(
                "forward_backward request unexpectedly split into sub-batches"
            )
        return chunk

    def _submit_forward_backward_request(
        self,
        request: pb2.ForwardBackwardRequest | _ForwardBackwardPiece,
        *,
        request_size: int | None = None,
        timeout: float | None,
        before_submit: Callable[[], None] | None = None,
    ) -> str:
        """Send a forward/backward request, uploading large bodies in chunks;
        ``before_submit`` runs between the upload and the request."""
        req = self._maybe_upload_request(request, request_size=request_size)
        if before_submit is not None:
            before_submit()
        response = self._client._rpc_with_retry(
            lambda: self._live_stub.ForwardBackward(
                req, metadata=self._live_metadata, timeout=timeout
            ),
            context="Forward-backward pass",
            heartbeat_check=self._check_heartbeat_health,
        )
        return response.request_id

    def _iter_forward_backward_sub_batches(
        self,
        request: pb2.ForwardBackwardRequest,
        data: Sequence[dict],
        plan: _ForwardBackwardRequestPlan,
    ) -> Iterator[tuple[_ForwardBackwardPiece, int]]:
        """Split samples into request-sized pieces; nothing is encoded yet."""
        source_input = request.forward_backward_input

        def new_chunk() -> pb2.ForwardBackwardRequest:
            chunk = pb2.ForwardBackwardRequest(
                model_id=request.model_id,
                forward_backward_input=_forward_backward_input_without_data(
                    source_input
                ),
            )
            if request.HasField("expected_policy_id"):
                chunk.expected_policy_id = request.expected_policy_id
            if request.HasField("seq_id"):
                chunk.seq_id = request.seq_id
            return chunk

        if len(data) != len(plan.datum_field_sizes):
            raise _data_changed()
        for sub_batch in plan.sub_batch_slices(request):
            piece = _ForwardBackwardPiece(
                new_chunk(), data[sub_batch], plan.datum_field_sizes[sub_batch]
            )
            yield piece, sub_batch.stop - sub_batch.start

    def _maybe_upload_request(
        self,
        req: pb2.ForwardBackwardRequest | _ForwardBackwardPiece,
        *,
        request_size: int | None = None,
    ) -> pb2.ForwardBackwardRequest:
        """Ship a large request body over parallel connections.

        A single gRPC message is bound to one TCP connection, whose kernel
        send buffer caps throughput at roughly one bufferful per round trip.
        Bodies at or above ``RIVER_UPLOAD_THRESHOLD_BYTES`` are serialized
        once, split into chunks, uploaded concurrently over the client's
        upload connection pool, and replaced with a thin request referencing
        the upload; the server assembles the identical bytes and processes
        them exactly as an inline request. Small bodies, and servers that
        predate the upload API (UNIMPLEMENTED), use the inline path. Set
        ``RIVER_REQUIRE_CHUNKED_UPLOAD=1`` to fail instead of falling back
        inline when a request crosses the threshold.

        A ``_ForwardBackwardPiece`` is serialized straight into the upload body,
        or built as a message only when it is sent inline.
        """
        piece = req if isinstance(req, _ForwardBackwardPiece) else None
        envelope = req if piece is None else piece.request

        def inline() -> pb2.ForwardBackwardRequest:
            return req if piece is None else piece.message()

        if self._client._chunked_upload_unsupported:
            if _REQUIRE_CHUNKED_UPLOAD:
                raise RiverConnectionError(
                    "Chunked upload is required but this API server does not support it",
                    status_code="UNIMPLEMENTED",
                )
            return inline()
        if request_size is not None:
            size = request_size
        elif piece is not None:
            size = piece.size
        else:
            size = req.ByteSize()
        if size < _UPLOAD_THRESHOLD_BYTES:
            return inline()
        chunk_bytes = max(_UPLOAD_CHUNK_BYTES, -(-size // _UPLOAD_MAX_CHUNKS))
        chunk_count = -(-size // chunk_bytes)
        try:
            created = self._client._rpc(
                lambda: self._live_stub.CreateUpload(
                    pb2.CreateUploadRequest(
                        model_id=envelope.model_id,
                        total_size=size,
                        chunk_count=chunk_count,
                    ),
                    metadata=self._live_metadata,
                ),
                context="Creating upload session",
            )
        except RiverConnectionError as error:
            if error.status_code == "UNIMPLEMENTED":
                # With opt-in compression this can be a transport rejection,
                # not evidence that the upload API is missing. Fail explicitly.
                if self._client._compression is not None:
                    raise
                self._client._chunked_upload_unsupported = True
                if _REQUIRE_CHUNKED_UPLOAD:
                    raise
                return inline()
            if _REQUIRE_CHUNKED_UPLOAD:
                raise
            # Chunking is an optimization: a failed session bootstrap (e.g.
            # RESOURCE_EXHAUSTED from leaked sessions, or a transient
            # transport error) must never fail a request the inline path can
            # still carry.
            _logger.warning(
                "Chunked upload unavailable (%s); sending request inline", error
            )
            return inline()
        parallelism = max(
            1,
            min(
                chunk_count,
                _UPLOAD_PARALLELISM,
                created.max_parallelism or _UPLOAD_PARALLELISM,
            ),
        )
        if piece is not None and piece.native:
            if size != piece.size:
                raise _data_changed()

            def upload() -> None:
                self._upload_native(
                    piece,
                    created.upload_id,
                    size=size,
                    chunk_bytes=chunk_bytes,
                    chunk_count=chunk_count,
                    parallelism=parallelism,
                )

        else:
            body = memoryview(
                req.SerializeToString() if piece is None else piece.serialize()
            )
            if len(body) != size:
                raise _data_changed()
            stubs = self._client._get_upload_stubs(parallelism)

            def send(index: int) -> None:
                chunk = pb2.UploadChunkRequest(
                    upload_id=created.upload_id,
                    chunk_index=index,
                    data=bytes(body[index * chunk_bytes : (index + 1) * chunk_bytes]),
                )
                for attempt in range(_UPLOAD_CHUNK_RETRIES):
                    try:
                        stubs[index % parallelism].UploadChunk(
                            chunk,
                            metadata=self._live_metadata,
                            timeout=_UPLOAD_CHUNK_TIMEOUT_SECS,
                        )
                        return
                    except grpc.RpcError as error:
                        if (
                            error.code() == grpc.StatusCode.UNIMPLEMENTED
                            or attempt + 1 == _UPLOAD_CHUNK_RETRIES
                        ):
                            raise RiverConnectionError.from_grpc_error(
                                error, f"Uploading chunk {index}"
                            ) from None
                        time.sleep(min(2.0 * (attempt + 1), 8.0))

            def upload() -> None:
                # Two workers per connection: chunks assigned to the same
                # connection run as concurrent HTTP/2 streams, so one chunk's
                # wire transfer overlaps the previous chunk's server-side
                # storage write. With one stream per connection the pipe
                # would sit idle for the duration of every storage write.
                # Each worker holds one chunk's copy of the body.
                with concurrent.futures.ThreadPoolExecutor(
                    max_workers=min(chunk_count, 2 * parallelism)
                ) as pool:
                    list(pool.map(send, range(chunk_count)))

        try:
            upload()
        except _NativeBodyUnavailable:
            # Rust could not read or encode a datum (a record file a commit
            # removed, say): upload the request built from its Python datums,
            # which read through their trajectories and raise what that build
            # raises, through this same chunked path. The abandoned session
            # expires on TTL.
            return self._maybe_upload_request(piece.python(), request_size=size)
        except RiverConnectionError as error:
            if _REQUIRE_CHUNKED_UPLOAD or (
                self._client._compression is not None
                and error.status_code == "UNIMPLEMENTED"
            ):
                raise
            # Same principle as above; the abandoned session expires on TTL.
            _logger.warning("Chunked upload failed (%s); sending request inline", error)
            return inline()
        thin = pb2.ForwardBackwardRequest(
            model_id=envelope.model_id, upload_id=created.upload_id
        )
        if envelope.HasField("expected_policy_id"):
            thin.expected_policy_id = envelope.expected_policy_id
        if envelope.HasField("seq_id"):
            thin.seq_id = envelope.seq_id
        return thin

    def _upload_native(
        self,
        piece: _ForwardBackwardPiece,
        upload_id: str,
        *,
        size: int,
        chunk_bytes: int,
        chunk_count: int,
        parallelism: int,
    ) -> None:
        """Upload a natively built body's chunks: Rust reads the datums'
        arrays, encodes them and sends the chunks, as ``send`` does in
        ``_maybe_upload_request``, without holding the GIL. A body Rust
        cannot read or encode is uploaded from its Python datums instead."""
        extension = _native_request.module()
        upload = _native_request.uploader(self._client).upload(
            piece.data.batch,
            *piece.envelope(),
            total_size=size,
            upload_id=upload_id,
            chunk_bytes=chunk_bytes,
            chunk_count=chunk_count,
            parallelism=parallelism,
            retries=_UPLOAD_CHUNK_RETRIES,
            timeout=_UPLOAD_CHUNK_TIMEOUT_SECS,
            metadata=self._live_metadata,
        )
        try:
            upload.wait()
        except extension.UploadError as error:
            raise _native_request.connection_error(error) from None
        except extension.BuildError as error:
            _native_body_failed(error)
            raise _NativeBodyUnavailable from error
        finally:
            # Stops the upload when this thread is interrupted.
            upload.cancel()

    def _submit_optim_step(
        self,
        model_id: str,
        seq_id: int,
        lr: float,
        beta1: float,
        beta2: float,
        eps: float,
        weight_decay: float,
        grad_clip_norm: float | None,
        expected_policy_id: str | None = None,
        idempotency_key: str | None = None,
        gradient_scale: float | None = None,
    ) -> str:
        """Fire optim step RPC without waiting. Returns request_id."""
        adam_params = pb2.AdamParams(
            learning_rate=lr,
            beta1=beta1,
            beta2=beta2,
            eps=eps,
            weight_decay=weight_decay,
        )
        if gradient_scale is not None:
            if not math.isfinite(gradient_scale) or gradient_scale <= 0:
                raise ValueError("gradient_scale must be finite and positive")
            self._client.get_server_capabilities().require("gradient_scale_v1")
            adam_params.gradient_scale = gradient_scale
        if grad_clip_norm is not None:
            adam_params.grad_clip_norm = grad_clip_norm
        req = pb2.OptimStepRequest(
            model_id=model_id,
            seq_id=seq_id,
            adam_params=adam_params,
        )
        if expected_policy_id is not None:
            req.expected_policy_id = expected_policy_id
        if idempotency_key is not None or expected_policy_id is not None:
            req.idempotency_key = idempotency_key or str(uuid.uuid4())
        response = self._client._rpc_with_retry(
            lambda: self._live_stub.OptimStep(req, metadata=self._live_metadata),
            context="Optimizer step",
            heartbeat_check=self._check_heartbeat_health,
        )
        return response.request_id

    def _save_weights(
        self,
        model_id: str,
        seq_id: int,
        name: str,
        mode: str,
        timeout: float,
        step: int,
        ttl_seconds: int | None = None,
        immutable: bool = False,
        expected_policy_id: str | None = None,
        durable: bool = True,
    ) -> Checkpoint:
        """Save checkpoint (training or inference mode)."""
        request_id = self._submit_save_weights(
            model_id=model_id,
            seq_id=seq_id,
            name=name,
            mode=mode,
            ttl_seconds=ttl_seconds,
            immutable=immutable,
            expected_policy_id=expected_policy_id,
            durable=durable,
        )
        result = self._wait_for_future(request_id, timeout=timeout, model_id=model_id)
        return self._save_weights_result(result, step=step, mode=mode)

    def _submit_save_weights(
        self,
        model_id: str,
        seq_id: int,
        name: str,
        mode: str,
        ttl_seconds: int | None = None,
        immutable: bool = False,
        expected_policy_id: str | None = None,
        durable: bool = True,
    ) -> str:
        req = pb2.SaveWeightsRequest(
            model_id=model_id,
            seq_id=seq_id,
            path=name,
            mode=mode,
            immutable=immutable,
            expected_policy_id=expected_policy_id,
            durable=durable,
        )
        if ttl_seconds is not None:
            req.ttl_seconds = ttl_seconds

        def submit():
            if not durable:
                self._client.get_server_capabilities().require(
                    "temporary_checkpoints_v1"
                )
            return self._live_stub.SaveWeights(req, metadata=self._live_metadata)

        response = self._client._rpc_with_retry(
            submit,
            context="Saving weights",
            heartbeat_check=self._check_heartbeat_health,
        )
        return response.request_id

    @staticmethod
    def _save_weights_result(result, *, step: int, mode: str) -> Checkpoint:
        if result.WhichOneof("response") != "save_weights":
            raise RiverError(
                f"Unexpected response type: {result.WhichOneof('response')}"
            )

        return Checkpoint(
            path=result.save_weights.path,
            step=step,
            checkpoint_type=mode,
            policy_version=PolicyVersion.from_proto(result.save_weights.policy_version),
        )

    def _load_weights(
        self,
        model_id: str,
        seq_id: int,
        path: str,
        load_optimizer: bool,
        timeout: float,
        drop_untrainable_modules: bool = False,
        deadline: float | None = None,
    ) -> pb2.LoadWeightsResponse:
        """Load weights from checkpoint; ``deadline`` also bounds the RPCs."""
        req = pb2.LoadWeightsRequest(
            model_id=model_id,
            seq_id=seq_id,
            path=path,
            optimizer=load_optimizer,
        )
        # Sent only when set, so older servers never see the field.
        if drop_untrainable_modules:
            req.drop_untrainable_modules = True

        response = self._client._rpc_with_retry(
            lambda: self._live_stub.LoadWeights(
                req,
                metadata=self._live_metadata,
                **_rpc_timeout(deadline, "loading weights"),
            ),
            context="Loading weights",
            heartbeat_check=self._check_heartbeat_health,
            **_retry_budget(deadline, "loading weights"),
        )
        result = self._wait_for_future(
            response.request_id,
            timeout=_bounded_timeout(timeout, deadline, "loading weights"),
            model_id=model_id,
        )
        return result.load_weights

    def _import_checkpoint(
        self,
        model_id: str,
        name: str,
        files: list[Path],
        manifests: list[pb2.ImportFileManifest],
        ttl_seconds: int | None,
        deadline: float,
    ) -> Checkpoint:
        """Create an adapter import, upload its two files, and commit it.

        ``deadline`` (a ``time.monotonic()`` value) bounds every RPC, retry
        and upload.
        """
        request = pb2.CreateCheckpointImportRequest(
            model_id=model_id,
            name=name,
            config=manifests[0],
            weights=manifests[1],
            # One key for every retry of this call, so a retry that follows a
            # lost response returns the same import.
            idempotency_key=str(uuid.uuid4()),
        )
        if ttl_seconds is not None:
            request.ttl_seconds = ttl_seconds

        def create() -> pb2.CreateCheckpointImportResponse:
            # The same key returns the same import, with freshly signed URLs.
            try:
                return self._client._rpc_with_retry(
                    lambda: self._live_stub.CreateCheckpointImport(
                        request,
                        metadata=self._live_metadata,
                        timeout=_remaining(deadline, "creating the import"),
                    ),
                    context="Creating checkpoint import",
                    max_wait_secs=_remaining(deadline, "creating the import"),
                    heartbeat_check=self._check_heartbeat_health,
                )
            except RiverConnectionError as error:
                if error.status_code == "UNIMPLEMENTED":
                    raise RiverError(
                        "This API endpoint does not support adapter import yet"
                    ) from error
                raise _import_refused(error, name) or error

        def commit() -> pb2.CommitCheckpointImportResponse:
            # Commit is idempotent. UNAVAILABLE means another commit holds
            # the session or validation is busy: retry within the budget.
            delay = _SUBMIT_RETRY_INITIAL_SLEEP_SECS
            while True:
                try:
                    return self._client._rpc(
                        lambda: self._live_stub.CommitCheckpointImport(
                            pb2.CommitCheckpointImportRequest(
                                import_id=created.import_id
                            ),
                            metadata=self._live_metadata,
                            timeout=_remaining(deadline, "committing the import"),
                        ),
                        context="Committing checkpoint import",
                    )
                except RiverConnectionError as error:
                    if (
                        error.status_code != "UNAVAILABLE"
                        or not self._client._enable_retries
                    ):
                        raise _import_refused(error, name) or error
                    wait = min(delay, _remaining(deadline, "committing the import"))
                    self._check_heartbeat_health()
                    time.sleep(wait)
                    delay = min(delay * 2, _SUBMIT_RETRY_MAX_SLEEP_SECS)

        created = create()
        try:
            for index, path in enumerate(files):
                for attempt in range(2):
                    if not (
                        created.HasField("config_upload")
                        and created.HasField("weights_upload")
                    ):
                        # The import is already committed: nothing to upload.
                        break
                    upload = (created.config_upload, created.weights_upload)[index]
                    try:
                        _resumable_upload.upload_file(
                            path,
                            upload.url,
                            dict(upload.headers),
                            timeout=_remaining(deadline, "uploading"),
                        )
                        break
                    except _resumable_upload.SignedUrlRejected:
                        # Signed URLs expire long before the import does.
                        if attempt:
                            raise
                        created = create()
            committed = commit()
        except BaseException:
            # Best effort: an abandoned import also expires on its own.
            try:
                self._client._rpc(
                    lambda: self._live_stub.AbortCheckpointImport(
                        pb2.AbortCheckpointImportRequest(import_id=created.import_id),
                        metadata=self._live_metadata,
                        timeout=_ABORT_TIMEOUT_SECS,
                    ),
                    context="Aborting checkpoint import",
                )
            except Exception as abort_error:
                _logger.warning("Could not abort checkpoint import: %s", abort_error)
            raise
        return Checkpoint(
            path=committed.checkpoint.river_path, step=0, checkpoint_type="inference"
        )

    @staticmethod
    def _prompts_to_proto(prompts: list[dict], into=None) -> list[pb2.InferencePrompt]:
        """Convert prompt dicts to InferencePrompt protos.

        With ``into`` (a repeated InferencePrompt field), build them in place
        there instead of copying long token lists into the parent afterwards.
        """
        new = pb2.InferencePrompt if into is None else into.add
        result = []
        for p in prompts:
            proto = new(
                prompt=p["prompt"],
                max_tokens=p.get("max_tokens", 256),
                temperature=p.get("temperature", 1.0),
                top_p=p.get("top_p", 1.0),
                top_k=p.get("top_k", 0),
                stop=p.get("stop", []),
            )
            if "seed" in p and p["seed"] is not None:
                proto.seed = p["seed"]
            if "logprobs" in p and p["logprobs"] is not None:
                proto.logprobs = p["logprobs"]
                if p["logprobs"] > 0:
                    proto.top_logprobs_format = 1
            if (
                "return_prompt_logprobs" in p
                and p["return_prompt_logprobs"] is not None
            ):
                proto.return_prompt_logprobs = p["return_prompt_logprobs"]
            if p.get("return_prompt_token_ids"):
                proto.return_prompt_token_ids = True
            if p.get("return_expert_routing"):
                proto.return_expert_routing = True
            if p.get("return_sampling_log_mass"):
                proto.return_sampling_log_mass = True
            routing_start = p.get("routing_start")
            if routing_start is not None:
                # Present without a start: the rows of the generated tokens.
                proto.routing_chunk.SetInParent()
                if routing_start != "generated":
                    proto.routing_chunk.start = routing_start
            routing_key = p.get("routing_key")
            if routing_key:
                proto.routing_key = routing_key
            # Pre-tokenized prompt: `prompt` stays empty and the ids are sent
            # as-is, bypassing server-side tokenization.
            input_ids = p.get("input_ids")
            if input_ids is not None and len(input_ids):
                # One prompt's ids as Python ints only while they are copied.
                proto.input_ids.extend(
                    input_ids.tolist()
                    if isinstance(input_ids, np.ndarray)
                    else input_ids
                )
            # Vision images ride through as raw bytes; preprocessing happens
            # server-side.
            if "images" in p and p["images"]:
                if any(isinstance(image, ImageHandle) for image in p["images"]):
                    proto.image_inputs.extend(
                        (
                            pb2.ImageInput(image_handle=image.id)
                            if isinstance(image, ImageHandle)
                            else pb2.ImageInput(data=bytes(image))
                        )
                        for image in p["images"]
                    )
                else:
                    proto.images.extend(bytes(image) for image in p["images"])
            result.append(proto)
        return result

    @staticmethod
    def _inference_to_dicts(response: pb2.InferenceResponse) -> list[dict]:
        """Convert InferenceResponse proto to list of result dicts.

        Dict shape (all lists present; empty when the server didn't populate them):
          * ``text`` (str)
          * ``token_logprobs`` (list[float]) — output tokens
          * ``tokens`` (list[str]) — output token strings; legacy field, may be
            empty when the server is on the native /generate path
          * ``prompt_token_logprobs`` (list[float])
          * ``token_ids`` (list[int]) — output token IDs; populated on native
            /generate, empty on the legacy /v1/completions path
          * ``prompt_token_ids`` (list[int])
          * ``top_logprobs`` (TopLogprobs | None) — output side top-K
          * ``prompt_top_logprobs`` (TopLogprobs | None) — prompt side top-K
          * ``sampling_log_masses`` (list[float]) — one per output token
            logprob when requested
          * ``metrics`` (dict[str, float]) — per-result scalar metrics; empty
            unless the request carried a recognized ``metrics_type`` token
        """
        return [
            {
                "text": r.text,
                "policy_spans": [
                    PolicySpan(span.end, PolicyVersion.from_proto(span.policy_version))
                    for span in r.policy_spans
                ],
                **(
                    {"kv_cache_policy_version": anchor}
                    if (
                        anchor := PolicyVersion.from_proto(
                            getattr(r, "kv_cache_policy_version", None)
                        )
                    )
                    is not None
                    else {}
                ),
                **{
                    name: value
                    for name in ("retained_kv", "cached_prompt_tokens", "prompt_tokens")
                    if (value := getattr(r, name, 0))
                },
                **(
                    {"policy_version": policy}
                    if (
                        policy := PolicyVersion.from_proto(
                            getattr(r, "policy_version", None)
                        )
                    )
                    is not None
                    else {}
                ),
                "token_logprobs": _optional_proto_list(r, "token_logprobs"),
                "tokens": _optional_proto_list(r, "tokens"),
                "prompt_token_logprobs": _optional_proto_list(
                    r, "prompt_token_logprobs"
                ),
                "token_ids": _optional_proto_list(r, "token_ids"),
                "prompt_token_ids": _optional_proto_list(r, "prompt_token_ids"),
                "top_logprobs": _result_top_logprobs(r, "top_logprobs"),
                "prompt_top_logprobs": _result_top_logprobs(r, "prompt_top_logprobs"),
                "sampling_log_masses": _optional_proto_list(r, "sampling_log_masses"),
                "expert_routing": _expert_routing_proto_to_dict(
                    getattr(r, "expert_routing", None)
                ),
                "metrics": dict(getattr(r, "metrics", {})),
            }
            for r in response.results
        ]

    def _sample_batched_from_training(
        self,
        model_id: str,
        prompts: list[dict],
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> list[dict]:
        """Sample from training model's current weights.

        Args:
            model_id: Training model ID.
            prompts: List of prompt dicts.
            timeout: Timeout in seconds.

        Returns:
            List of result dicts with 'text', 'token_logprobs', etc.
        """
        request_id = self._submit_sample_batched_from_training(
            model_id=model_id,
            prompts=prompts,
        )
        result = self._wait_for_future(
            request_id,
            timeout=timeout,
            model_id=model_id,
        )

        if result.WhichOneof("response") != "inference":
            raise RiverError(
                f"Unexpected response type: {result.WhichOneof('response')}"
            )

        return self._inference_to_dicts(result.inference)

    def _submit_sample_batched_from_training(
        self,
        model_id: str,
        prompts: list[dict],
        metrics_type: str = "",
        timeout: float | None = None,
    ) -> str:
        """Submit sampling from training model's current weights."""
        req = pb2.SampleFromTrainingRequest(
            model_id=model_id,
            prompts=self._prompts_to_proto(prompts),
            metrics_type=metrics_type,
        )
        response = self._client._rpc_with_retry(
            lambda: self._live_stub.SampleFromTraining(
                req, metadata=self._live_metadata, timeout=timeout
            ),
            context="Pool sample from training",
            max_wait_secs=(
                timeout
                if timeout is not None
                else _HEARTBEAT_UNHEALTHY_AFTER_TRANSPORT_SECS
            ),
            heartbeat_check=self._check_heartbeat_health,
        )
        return response.request_id

    def _generate_from_base_model(
        self,
        base_model: str,
        prompts: list[dict],
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> list[dict]:
        """Generate from a base model (no LoRA).

        Args:
            base_model: Base model name.
            prompts: List of prompt dicts.
            timeout: Timeout in seconds.

        Returns:
            List of result dicts with 'text', 'token_logprobs', etc.
        """
        operation_started_at = time.monotonic()
        request_id = self._submit_generate_from_base_model(
            base_model=base_model,
            prompts=prompts,
            timeout=timeout,
        )
        remaining_timeout = timeout - (time.monotonic() - operation_started_at)
        if remaining_timeout <= 0:
            raise RiverTimeoutError(
                f"Operation {request_id} timed out after {timeout}s",
                request_id=request_id,
            )
        result = self._wait_for_future(request_id, timeout=remaining_timeout)

        if result.WhichOneof("response") != "inference":
            raise RiverError(
                f"Unexpected response type: {result.WhichOneof('response')}"
            )

        return self._inference_to_dicts(result.inference)

    def _submit_generate_from_base_model(
        self,
        base_model: str,
        prompts: list[dict],
        metrics_type: str = "",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> str:
        """Submit generation from a base model."""
        deadline = time.monotonic() + timeout
        req = pb2.InferenceGenerateRequest(
            base_model=base_model,
            prompts=self._prompts_to_proto(prompts),
            metrics_type=metrics_type,
        )

        def submit():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RiverTimeoutError(
                    f"Pool generate timed out after {timeout}s before submission"
                )
            return self._live_stub.InferenceGenerate(
                req,
                metadata=self._live_metadata,
                timeout=remaining,
            )

        response = self._client._rpc_with_retry(
            submit,
            context="Pool generate",
            max_wait_secs=timeout,
            heartbeat_check=self._check_heartbeat_health,
        )
        return response.request_id

    def _sample_from_checkpoint(
        self,
        checkpoint_path: str,
        base_model: str,
        prompts: list[dict],
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> tuple[list[dict], str]:
        """Sample from a saved checkpoint.

        Args:
            checkpoint_path: ``river://`` checkpoint path.
            base_model: Base model name.
            prompts: List of prompt dicts.
            timeout: Timeout in seconds.

        Returns:
            Tuple of (result dicts, request_id).
        """
        operation_started_at = time.monotonic()
        request_id = self._submit_sample_from_checkpoint(
            checkpoint_path=checkpoint_path,
            base_model=base_model,
            prompts=prompts,
            timeout=timeout,
        )
        remaining_timeout = timeout - (time.monotonic() - operation_started_at)
        if remaining_timeout <= 0:
            raise RiverTimeoutError(
                f"Operation {request_id} timed out after {timeout}s",
                request_id=request_id,
            )
        result = self._wait_for_future(request_id, timeout=remaining_timeout)

        if result.WhichOneof("response") != "inference":
            raise RiverError(
                f"Unexpected response type: {result.WhichOneof('response')}"
            )

        return self._inference_to_dicts(result.inference), request_id

    def _submit_sample_from_checkpoint(
        self,
        checkpoint_path: str,
        base_model: str,
        prompts: list[dict],
        metrics_type: str = "",
        timeout: float = _DEFAULT_TIMEOUT_SECS,
    ) -> str:
        """Submit sampling from a saved checkpoint."""
        deadline = time.monotonic() + timeout
        req = pb2.SampleFromCheckpointRequest(
            checkpoint_path=checkpoint_path,
            base_model=base_model,
            prompts=self._prompts_to_proto(prompts),
            metrics_type=metrics_type,
        )

        def submit():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RiverTimeoutError(
                    f"Pool sample from checkpoint timed out after {timeout}s "
                    "before submission"
                )
            return self._live_stub.SampleFromCheckpoint(
                req,
                metadata=self._live_metadata,
                timeout=remaining,
            )

        response = self._client._rpc_with_retry(
            submit,
            context="Pool sample from checkpoint",
            max_wait_secs=timeout,
            heartbeat_check=self._check_heartbeat_health,
        )
        return response.request_id


class SessionContext:
    """Context manager for Session with auto-heartbeat."""

    def __init__(
        self,
        client: Client,
        tags: dict[str, str],
        timeout: float,
        *,
        capacity_hints: bool = False,
        scheduling_priority: int | None = None,
        before_poll: Callable[[], None] | None = None,
        on_session_creation_attempted: Callable[[], None] | None = None,
        on_session_created: Callable[[], None] | None = None,
        on_session_closed: Callable[[], None] | None = None,
    ):
        self._client = client
        self._capacity_hints = capacity_hints
        self._scheduling_priority = scheduling_priority
        self._tags = tags
        self._timeout = timeout
        self._before_poll = before_poll
        self._on_session_creation_attempted = on_session_creation_attempted
        self._on_session_created = on_session_created
        self._on_session_closed = on_session_closed
        self._session: Session | None = None
        self._session_creation_attempted_reported = False
        self._session_created_reported = False
        self._enter_attempted = False
        self._closed = False

    def _report_session_creation_attempted(self) -> None:
        if self._session_creation_attempted_reported:
            return
        self._session_creation_attempted_reported = True
        if self._on_session_creation_attempted is not None:
            self._on_session_creation_attempted()

    def _report_session_created(self) -> None:
        if self._session_created_reported:
            return
        self._session_created_reported = True
        if self._on_session_created is not None:
            self._on_session_created()

    def _close_session(self, primary_error: BaseException | None = None) -> None:
        if self._session is None or self._closed:
            return
        self._closed = True
        cleanup_errors: list[BaseException] = []
        try:
            self._session._unload_all_models()
        except BaseException as error:
            cleanup_errors.append(error)
        try:
            self._session._stop_heartbeat()
        except BaseException as error:
            cleanup_errors.append(error)
        try:
            self._session._close_images()
        except BaseException as error:
            cleanup_errors.append(error)
        # Last, so metrics never delay model cleanup.
        self._session._drain_metrics()
        if not cleanup_errors and self._on_session_closed is not None:
            try:
                self._on_session_closed()
            except BaseException as error:
                cleanup_errors.append(error)
        if primary_error is not None:
            for error in cleanup_errors:
                primary_error.add_note(
                    "River session cleanup also failed: "
                    f"{type(error).__name__}: {error}"
                )
            return
        if cleanup_errors:
            first = cleanup_errors[0]
            for error in cleanup_errors[1:]:
                first.add_note(
                    "River session cleanup also failed: "
                    f"{type(error).__name__}: {error}"
                )
            raise first

    def __enter__(self) -> Session:
        if self._enter_attempted:
            raise RuntimeError("River SessionContext cannot be entered more than once")
        self._enter_attempted = True
        deadline = time.monotonic() + self._timeout
        self._session = self._client._create_session(
            self._tags,
            timeout=self._timeout,
            before_poll=self._before_poll,
            on_session_creation_attempted=self._report_session_creation_attempted,
            on_session_created=self._report_session_created,
        )
        try:
            # Preserve compatibility with test doubles and older internal
            # clients that return without invoking the response-bound callback.
            self._report_session_created()
            self._session.capacity_hints = self._capacity_hints
            self._session._start_heartbeat()
            # Before any model exists: models and their requests take the
            # session's priority when they are created.
            if self._scheduling_priority is not None:
                self._session._set_scheduling_priority(
                    self._scheduling_priority, deadline
                )
        except BaseException as error:
            self._close_session(error)
            raise
        return self._session

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self._close_session(exc_val)


_CONNECTION_ARGS = ("endpoint", "port", "use_ssl")


def _endpoint_from_env_unless_passed(init):
    """Fill ``endpoint``, ``port`` and ``use_ssl`` from ``RIVER_GRPC_URL`` when
    the caller passes none of them; the signature and defaults are unchanged."""
    signature = inspect.signature(init)

    @wraps(init)
    def wrapper(self, *args, **kwargs):
        # Reject a malformed RIVER_PROXY_URL here rather than on the first call.
        _env_overrides.river_proxy_opener()
        try:
            bound = signature.bind(self, *args, **kwargs).arguments
        except TypeError:
            return init(self, *args, **kwargs)
        passed = [name for name in _CONNECTION_ARGS if name in bound]
        if passed:
            _env_overrides.log_grpc_url_ignored(passed)
            return init(self, *args, **kwargs)
        target = _env_overrides.grpc_target_from_env()
        if target is None:
            return init(self, *args, **kwargs)
        return init(
            self,
            *args,
            endpoint=target.endpoint,
            port=target.port,
            use_ssl=target.use_ssl,
            **kwargs,
        )

    return wrapper


class Client:
    """River API client.

    Connects to the River API server over gRPC with automatic retry on
    transient failures and connection keepalive.
    """

    @_endpoint_from_env_unless_passed
    def __init__(
        self,
        api_key: str,
        endpoint: str = "api.river.ai",
        port: int = 443,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        use_ssl: bool = True,
        enable_retries: bool = True,
        image_upload_concurrency: int = 4,
        compression: Literal["gzip"] | None = None,
        transport: TransportOptions | None = None,
        scheduling_priority: int | None = None,
        rest_url: str | None = None,
    ):
        """Create a River client.

        Args:
            api_key: API key for authentication
            endpoint: API endpoint hostname
            port: API port
            timeout: Default timeout for operations
            use_ssl: Whether to use SSL
            image_upload_concurrency: Maximum simultaneous async image RPCs (default 4).
            enable_retries: Whether submit RPCs and gRPC transport may retry
                transient failures. Disable this for fail-closed evaluation
                protocols that require one server submission per model turn.
            compression: Set to "gzip" to compress gRPC requests. The server
                must enable compression; otherwise calls fail with UNIMPLEMENTED
                instead of falling back. Compressed responses are decoded
                automatically. None preserves uncompressed requests.
            transport: Limits on receiving sampling results, used by every
                session, model and RL engine of this client. None keeps the
                defaults; see ``TransportOptions``.
            scheduling_priority: Priority tier every session of this client
                starts at, unless ``session()`` names another. None keeps the
                API key's priority.
            rest_url: Base URL of the REST API (``https://host[:port]``,
                optionally with a path prefix), used for deployment calls.
                None uses ``RIVER_CLIENT_REST_URL`` when set, else derives it from
                ``endpoint``, ``port`` and ``use_ssl``.

        Environment variables, all optional; with none set nothing changes:

        - ``RIVER_GRPC_URL``: the endpoint when none of ``endpoint``,
          ``port`` and ``use_ssl`` is passed (passing any of them ignores
          it). ``host:port`` or ``https://`` / ``grpcs://host[:port]`` for
          TLS (default port 443), ``http://`` / ``grpc://host[:port]`` for
          plaintext (default 80).
        - ``RIVER_CLIENT_REST_URL``: the REST base URL unless ``rest_url``
          is passed, so gRPC and REST can go to different hosts.
        - ``RIVER_PROXY_URL``: a proxy for this client's REST calls and River
          Console metrics, ``http://[user:pass@]host:port`` (plaintext to the
          proxy) or ``https://[user:pass@]host:port`` (TLS to the proxy, its
          certificate verified like any HTTPS server's). HTTPS calls are
          CONNECT-tunnelled with their own TLS inside, so the proxy never sees
          the request or its ``Authorization`` header; plain-HTTP calls are
          forwarded like any proxied HTTP request, which the proxy can read.
          Redirects are not followed through it. gRPC does not use it, and other HTTP traffic
          keeps the standard ``HTTP(S)_PROXY`` / ``NO_PROXY`` handling.

        A malformed value raises ``ValueError`` here, with any credentials
        redacted.
        """
        if compression not in (None, "gzip"):
            raise ValueError('compression must be None or "gzip"')
        if transport is None:
            transport = TransportOptions()
        if not isinstance(transport, TransportOptions):
            raise TypeError("transport must be a TransportOptions or None")
        self.transport = transport
        self._scheduling_priority = _scheduling_priority(scheduling_priority)
        self._api_key = api_key
        self._endpoint = endpoint
        self._port = port
        self._rest_url = _env_overrides.resolve_rest_url(rest_url)
        self._timeout = timeout
        self._use_ssl = use_ssl
        self._enable_retries = bool(enable_retries)
        self._compression = compression
        self._channel_options = _grpc_channel_options(
            enable_retries=self._enable_retries, compression=compression
        )
        self._channel: grpc.Channel | None = None
        self._stub: pb2_grpc.RiverServiceStub | None = None
        self._session_channel: grpc.Channel | None = None
        self._session_stub: pb2_grpc.RiverServiceStub | None = None
        self._heartbeat_channel: grpc.Channel | None = None
        self._heartbeat_stub: pb2_grpc.RiverServiceStub | None = None
        self._heartbeat_lock = threading.Lock()
        self._upload_channels: list[grpc.Channel] = []
        self._upload_stubs: list[pb2_grpc.RiverServiceStub] = []
        self._metric_writers: weakref.WeakSet[_run_metrics._RunMetrics] = (
            weakref.WeakSet()
        )
        self._metric_writers_lock = threading.Lock()
        self._chunked_upload_unsupported = False
        self._image_uploads = ImageUploads(self, image_upload_concurrency)
        self._image_cache = tempfile.TemporaryDirectory(prefix="river-images-")
        self._local_images = ImageStore(self._image_cache.name)

    def _upload_image(
        self, data, session_id, idempotency_key, timeout, stub, session_scoped
    ):
        if not isinstance(data, (bytes, bytearray, memoryview)) or not data:
            raise ValueError("image data must be nonempty bytes")
        if not isinstance(session_scoped, bool):
            raise TypeError("session_scoped must be a bool")
        key = (
            str(uuid.UUID(idempotency_key))
            if idempotency_key is not None
            else str(uuid.uuid4())
        )
        # Freeze mutable buffers once so retries and local recovery use identical bytes.
        data = bytes(data)
        # Persist before starting the RPC, so every returned handle has recoverable bytes.
        digest = self._local_images.put(data)
        response = self._rpc_with_retry(
            lambda: stub.UploadImage(
                pb2.UploadImageRequest(
                    idempotency_key=key,
                    data=bytes(data),
                    session_id=session_id,
                    unscoped=not session_scoped,
                ),
                metadata=self._get_metadata(),
                timeout=self._timeout if timeout is None else timeout,
            ),
            context="Uploading image",
        )
        if (
            response.sha256 != digest
            or response.session_id != session_id
            or response.byte_count != len(data)
        ):
            raise ValueError("uploaded image metadata does not match content/session")
        return ImageHandle(
            id=response.id,
            sha256=response.sha256,
            byte_count=response.byte_count,
            width=response.width,
            height=response.height,
            session_id=response.session_id,
        )

    def _release_image(
        self, session_id, image, idempotency_key, stub, *, close_session=False
    ):
        if not close_session and (image is None) == (idempotency_key is None):
            raise ValueError("provide exactly one image handle or upload key")
        if image is not None:
            # The server names an image by its uploading session, which may be
            # another session of this user when the image is unscoped.
            session_id = image.session_id
        request = pb2.ReleaseImageRequest(
            session_id=session_id,
            image_handle=image.id if image is not None else "",
            idempotency_key=(
                str(uuid.UUID(idempotency_key)) if idempotency_key is not None else ""
            ),
            close_session=close_session,
        )
        self._rpc_with_retry(
            lambda: stub.ReleaseImage(
                request, metadata=self._get_metadata(), timeout=self._timeout
            ),
            context="Releasing image",
        )

    async def aclose(self) -> None:
        """Drain started image uploads and close connections off the event loop."""
        await asyncio.to_thread(self.close)

    def _new_async_channel(self, extra_options=(), *, compression=True):
        # The sampling collector owns this channel on its event loop and closes
        # it before that loop exits; Client can be reused across asyncio.run calls.
        target = f"{self._endpoint}:{self._port}"
        options = [*self._channel_options, *extra_options]
        if not compression:
            options = [
                option
                for option in options
                if option[0] != "grpc.default_compression_algorithm"
            ]
        if self._use_ssl:
            return grpc.aio.secure_channel(
                target, grpc.ssl_channel_credentials(), options=options
            )
        return grpc.aio.insecure_channel(target, options=options)

    def _get_channel(self) -> grpc.Channel:
        """Get or create gRPC channel."""
        if self._channel is None:
            target = f"{self._endpoint}:{self._port}"
            if self._use_ssl:
                credentials = grpc.ssl_channel_credentials()
                self._channel = grpc.secure_channel(
                    target, credentials, options=self._channel_options
                )
            else:
                self._channel = grpc.insecure_channel(
                    target, options=self._channel_options
                )
        return self._channel

    def _get_stub(self) -> pb2_grpc.RiverServiceStub:
        """Get or create gRPC stub."""
        if self._stub is None:
            self._stub = pb2_grpc.RiverServiceStub(self._get_channel())
        return self._stub

    def _get_session_stub(self) -> pb2_grpc.RiverServiceStub:
        """Return a stub whose transport cannot retry ambiguous session creation."""
        if self._session_stub is None:
            target = f"{self._endpoint}:{self._port}"
            options = _grpc_channel_options(
                enable_retries=False, compression=self._compression
            )
            if self._use_ssl:
                self._session_channel = grpc.secure_channel(
                    target, grpc.ssl_channel_credentials(), options=options
                )
            else:
                self._session_channel = grpc.insecure_channel(target, options=options)
            self._session_stub = pb2_grpc.RiverServiceStub(self._session_channel)
        return self._session_stub

    def _get_upload_stubs(self, n: int) -> list[pb2_grpc.RiverServiceStub]:
        """Grow the parallel-upload pool to ``n`` connections and return it.

        Each pool channel sets ``grpc.use_local_subchannel_pool`` so it owns a
        genuinely separate TCP connection: without it, channels to the same
        target share one subchannel from the process-global pool and parallel
        uploads silently collapse onto a single connection (whose kernel send
        buffer is exactly the bottleneck this pool exists to multiply).
        Channels persist across steps so later uploads skip connection
        establishment and TCP slow-start.
        """
        target = f"{self._endpoint}:{self._port}"
        with _UPLOAD_STUBS_LOCK:
            while len(self._upload_stubs) < n:
                options = [
                    *self._channel_options,
                    ("grpc.use_local_subchannel_pool", 1),
                ]
                if self._use_ssl:
                    channel = grpc.secure_channel(
                        target, grpc.ssl_channel_credentials(), options=options
                    )
                else:
                    channel = grpc.insecure_channel(target, options=options)
                self._upload_channels.append(channel)
                self._upload_stubs.append(pb2_grpc.RiverServiceStub(channel))
            return self._upload_stubs[:n]

    def _heartbeat_rpc(
        self, session_id: str, *, timeout: float
    ) -> pb2.SessionHeartbeatResponse:
        # Sessions share this transport. Reconnecting must not cancel another
        # session's heartbeat, and waiting for it must fit the caller's deadline.
        deadline = time.monotonic() + timeout
        if not self._heartbeat_lock.acquire(timeout=timeout):
            raise RiverConnectionError(
                "Timed out waiting for the heartbeat channel",
                status_code="DEADLINE_EXCEEDED",
            )
        try:
            req = pb2.SessionHeartbeatRequest(session_id=session_id)
            try:
                response = self._rpc(
                    lambda: self._get_heartbeat_stub().SessionHeartbeat(
                        req,
                        metadata=self._get_metadata(),
                        timeout=max(0.0, deadline - time.monotonic()),
                    ),
                    context="Session heartbeat",
                )
            except RiverConnectionError as error:
                if error.status_code in _TRANSIENT_GRPC_STATUS_CODES:
                    self._reset_heartbeat_channel()
                raise
            if not response.success:
                raise SessionHeartbeatError("Session heartbeat rejected by server")
            return response
        finally:
            self._heartbeat_lock.release()

    def _get_heartbeat_channel(self) -> grpc.Channel:
        """Get or create dedicated heartbeat gRPC channel."""
        if self._heartbeat_channel is None:
            target = f"{self._endpoint}:{self._port}"
            if self._use_ssl:
                credentials = grpc.ssl_channel_credentials()
                self._heartbeat_channel = grpc.secure_channel(
                    target, credentials, options=self._channel_options
                )
            else:
                self._heartbeat_channel = grpc.insecure_channel(
                    target, options=self._channel_options
                )
        return self._heartbeat_channel

    def _get_heartbeat_stub(self) -> pb2_grpc.RiverServiceStub:
        """Get or create dedicated heartbeat stub."""
        if self._heartbeat_stub is None:
            self._heartbeat_stub = pb2_grpc.RiverServiceStub(
                self._get_heartbeat_channel()
            )
        return self._heartbeat_stub

    def _reset_heartbeat_channel(self) -> None:
        """Replace the transport while the caller holds ``_heartbeat_lock``."""
        channel = self._heartbeat_channel
        self._heartbeat_channel = None
        self._heartbeat_stub = None
        if channel is not None:
            channel.close()

    def _get_metadata(self) -> list[tuple[str, str]]:
        """Get gRPC metadata with authentication and client attribution."""
        return [
            ("x-api-key", self._api_key),
            ("x-river-client", _CLIENT_IDENTIFIER),
        ]

    def _http_base_url(self) -> str:
        if self._rest_url is not None:
            return self._rest_url
        return _http_base_url(self._endpoint, self._port, self._use_ssl)

    def _http_authorization_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "x-river-client": _CLIENT_IDENTIFIER,
        }

    def _rpc(self, fn, context: str = "API call"):
        """Execute a gRPC call, converting errors to RiverConnectionError."""
        try:
            return fn()
        except grpc.RpcError as e:
            raise RiverConnectionError.from_grpc_error(e, context) from None

    def _rpc_with_retry(
        self,
        fn,
        context: str = "API call",
        max_wait_secs: float = _HEARTBEAT_UNHEALTHY_AFTER_TRANSPORT_SECS,
        heartbeat_check=None,
    ):
        """Like ``_rpc``, but retries ``UNAVAILABLE`` up to ``max_wait_secs``.

        Intended for Submit RPCs (the first call of each user-facing
        operation). gRPC's built-in retry policy already absorbs short
        UNAVAILABLE bursts (~15s budget); this wrapper extends that window
        to the same span the heartbeat thread tolerates transport failures
        (``_HEARTBEAT_UNHEALTHY_AFTER_TRANSPORT_SECS``), so an extended
        transport or service outage doesn't kill the training run before
        it even gets a ``request_id``.

        Trade-off: UNAVAILABLE does not guarantee the server hasn't already
        seen the request. Transport resets can happen after the request has
        been forwarded and partially processed, so a retry can queue a
        duplicate operation server-side with a fresh ``request_id``. This is
        the same exposure gRPC's built-in retry already has today — the wrapper
        scales the window, not the risk.
        ``DEADLINE_EXCEEDED`` is explicitly not retried because it's a
        stronger signal that the server has started work.

        If ``heartbeat_check`` is provided, it's invoked between retries and
        may raise ``SessionHeartbeatError`` to abort early when the session
        has been silent past its own tolerance window.
        """
        if not self._enable_retries:
            return self._rpc(fn, context)
        start = time.monotonic()
        sleep = _SUBMIT_RETRY_INITIAL_SLEEP_SECS
        while True:
            try:
                return self._rpc(fn, context)
            except RiverConnectionError as error:
                if error.status_code != "UNAVAILABLE":
                    raise
                elapsed = time.monotonic() - start
                if elapsed >= max_wait_secs:
                    raise
                if heartbeat_check is not None:
                    heartbeat_check()
                wait = min(sleep, max_wait_secs - elapsed)
                if wait <= 0:
                    raise
                time.sleep(wait)
                sleep = min(sleep * 2, _SUBMIT_RETRY_MAX_SLEEP_SECS)

    def _create_session(
        self,
        tags: dict[str, str],
        *,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        before_poll: Callable[[], None] | None = None,
        on_session_creation_attempted: Callable[[], None] | None = None,
        on_session_created: Callable[[], None] | None = None,
    ) -> Session:
        """Create a new session."""
        deadline = time.monotonic() + timeout
        req = pb2.CreateSessionRequest(tags=tags, sdk_version=_CLIENT_IDENTIFIER)

        def create():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RiverTimeoutError(f"Creating session timed out after {timeout}s")
            return self._get_session_stub().CreateSession(
                req,
                metadata=self._get_metadata(),
                timeout=remaining,
                # Wait through connection loss/re-resolution before dispatch,
                # without replaying a creation whose acknowledgement was lost.
                wait_for_ready=True,
            )

        # A transport error may arrive after the server committed the session.
        # Publish ownership before the only RPC attempt and never replay it.
        if on_session_creation_attempted is not None:
            on_session_creation_attempted()
        response = self._rpc(create, "Creating session")

        if response.error_message:
            raise RiverError(response.error_message)
        if on_session_created is not None:
            on_session_created()
        # Server-to-client notice channel: the server uses warning_message
        # for things the user should act on (e.g. "this SDK version is
        # deprecated, please upgrade") and info_message for FYI notices.
        if response.warning_message:
            warnings.warn(response.warning_message, stacklevel=3)
        if response.info_message:
            _logger.info("%s", response.info_message)

        return Session(
            client=self,
            session_id=response.session_id,
            stub=self._get_stub(),
            metadata=self._get_metadata(),
            before_poll=before_poll,
        )

    def session(
        self,
        *,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        capacity_hints: bool = False,
        scheduling_priority: int | None = None,
        before_poll: Callable[[], None] | None = None,
        on_session_creation_attempted: Callable[[], None] | None = None,
        on_session_created: Callable[[], None] | None = None,
        on_session_closed: Callable[[], None] | None = None,
        **tags: str,
    ) -> SessionContext:
        """Create a session context manager.

        Args:
            timeout: End-to-end session-creation timeout in seconds.
            capacity_hints: Print meaningful capacity changes to stderr when
                enabled (default False). ``session.capacity_status`` is always
                available for custom displays.
            scheduling_priority: Priority tier the session starts at, before
                any model is created, such as 150. None uses the client's
                ``scheduling_priority``. The server refuses a tier above the
                owner's ceiling, or any tier where session tiers are off, and
                entering the session then raises.
            **tags: Optional tags for the session

        Returns:
            Context manager that yields a Session
        """
        return SessionContext(
            self,
            tags,
            timeout,
            capacity_hints=capacity_hints,
            scheduling_priority=(
                self._scheduling_priority
                if scheduling_priority is None
                else _scheduling_priority(scheduling_priority)
            ),
            before_poll=before_poll,
            on_session_creation_attempted=on_session_creation_attempted,
            on_session_created=on_session_created,
            on_session_closed=on_session_closed,
        )

    def _wait_for_future(
        self,
        request_id: str,
        timeout: float = _DEFAULT_TIMEOUT_SECS,
        poll_interval: float = 0.1,
        *,
        model_id: str | None = None,
        retry_connection_errors: bool = True,
        before_poll: Callable[[], None] | None = None,
    ) -> pb2.RetrieveFutureResponse:
        """Poll for async operation result (stateless, no session)."""
        deadline = time.monotonic() + timeout
        poll_retry_sleep = _POLL_RETRY_INITIAL_SLEEP_SECS
        poll_retries = 0

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RiverTimeoutError(
                    f"Operation {request_id} timed out after {timeout}s",
                    request_id=request_id,
                )

            req = pb2.RetrieveFutureRequest(request_id=request_id)
            if model_id is not None:
                req.model_id = model_id
            if before_poll is not None:
                before_poll()
            try:
                response = self._rpc(
                    lambda: self._get_stub().RetrieveFuture(
                        req,
                        metadata=self._get_metadata(),
                        timeout=remaining,
                    ),
                    context="Retrieving operation result",
                )
            except RiverConnectionError as error:
                if not retry_connection_errors:
                    raise
                # Terminal errors never clear by retrying (auth / identity /
                # argument / state) — surface them immediately.
                if error.status_code in _POLL_TERMINAL_STATUS_CODES:
                    raise
                # UNAVAILABLE / DEADLINE_EXCEEDED: the request is still in flight
                # server-side (server rolling / overloaded), so wait it out with
                # no consecutive cap. Everything else (INTERNAL/UNKNOWN/ABORTED/
                # RESOURCE_EXHAUSTED, incl. HTTP/2 stream resets) is also retried —
                # the poll is idempotent — but bounded, so a deterministically
                # failing response surfaces instead of hanging until the timeout.
                if not _is_transient_connection_error(error):
                    poll_retries += 1
                    if poll_retries > _POLL_MAX_RETRIES:
                        raise
                time.sleep(min(poll_retry_sleep, max(0.0, deadline - time.monotonic())))
                poll_retry_sleep = min(poll_retry_sleep * 2, _POLL_RETRY_MAX_SLEEP_SECS)
                continue
            poll_retry_sleep = _POLL_RETRY_INITIAL_SLEEP_SECS
            poll_retries = 0

            response_type = response.WhichOneof("response")

            if response_type == "try_again":
                time.sleep(min(poll_interval, max(0.0, deadline - time.monotonic())))
                continue
            if response_type == "failed":
                error = response.failed
                raise failed_operation_error(error.error_category, error.message)

            return response

    def sample(
        self,
        prompts: str | list[str] | None = None,
        *,
        base_model: str,
        checkpoint: str | Checkpoint | None = None,
        num_samples: int = 1,
        max_tokens: int = 256,
        temperature: float = 1.0,
        top_p: float = 1.0,
        top_k: int = -1,
        stop: list[str] | None = None,
        seed: int | None = None,
        return_prompt_logprobs: bool = False,
        logprobs: int | None = None,
        return_sampling_log_mass: bool = False,
        images: list[Image] | list[list[Image]] | None = None,
        prompt_token_ids: list[int] | list[list[int]] | None = None,
        model_input: list[dict] | list[list[dict]] | None = None,
        tokenizer: Any | None = None,
        metrics_type: str = "",
        timeout: float | None = None,
    ) -> list[Sample]:
        """Sample from a base model or a saved checkpoint (no session required).

        Args:
            prompts: Single prompt string or list of prompts.
                Mutually exclusive with ``prompt_token_ids``.
            base_model: Base model name
                (e.g. ``"Qwen/Qwen3.6-35B-A3B-FP8"``); with ``checkpoint``,
                the base model the checkpoint was trained from.
            checkpoint: Optional ``river://`` path or :class:`Checkpoint`
                object. Samples from the checkpoint's saved LoRA or full-weight
                weights, subject to the checkpoint's access permissions.
            num_samples: Number of independent samples per prompt.
            max_tokens: Maximum tokens to generate per sample.
            temperature: Sampling temperature.
            top_p: Nucleus sampling threshold.
            top_k: Top-k sampling (-1 = disabled).
            stop: Stop sequences.
            seed: Random seed (varied per sample automatically).
            return_prompt_logprobs: Whether to return prompt token logprobs.
            logprobs: If set to ``K > 0``, request the top-K alternative
                logprobs at each position. Off by default — enabling it
                roughly halves server throughput.
            return_sampling_log_mass: Also return ``Sample.sampling_log_masses``:
                per output token, the log of the tempered probability mass in
                the top-k/top-p set it was drawn from, so
                ``exp(logprob - log_mass)`` is its sampled probability.
            images: Optional raw image bytes for multimodal sampling.
                See :meth:`Model.sample` for the per-prompt vs.
                broadcast semantics.
            prompt_token_ids: Pre-tokenized prompt(s); mutually exclusive
                with ``prompts``. See :meth:`Model.sample` for details.
            model_input: Training-style chunk list(s); mutually exclusive
                with ``prompts`` / ``prompt_token_ids`` / ``images``.
                See :meth:`Model.sample` for details.
            tokenizer: Optional tokenizer name or already-loaded tokenizer.
                Defaults to ``base_model`` after applying River model-alias
                resolution.
            metrics_type: Opaque server-interpreted token enabling extra
                scalar metrics on the response. Unrecognized values are
                silently ignored; when recognized, per-result metrics
                appear on ``Sample.metrics``.
            timeout: Timeout in seconds.

        Returns:
            Flat ``list[Sample]`` — all samples across all prompts.
            For a single prompt with ``num_samples=1`` (the default),
            this is a list with one element: ``result[0].text``.
        """
        timeout = timeout if timeout is not None else self._timeout

        if isinstance(prompts, str):
            prompts = [prompts]

        tokenizer = load_tokenizer(tokenizer, base_model=base_model)
        prompts, prompt_token_ids, images = _resolve_model_input(
            model_input,
            prompts=prompts,
            prompt_token_ids=prompt_token_ids,
            images=images,
            tokenizer=tokenizer,
        )

        # Use the shared ``_build_sample_prompt_dicts`` helper so the
        # images normalization (None / list[Image] / list[list[Image]])
        # is consistent across Client.sample / Session.sample / Model.sample.
        prompt_list, prompt_dicts = _build_sample_prompt_dicts(
            prompts,
            num_samples=num_samples,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            stop=stop,
            seed=seed,
            return_prompt_logprobs=return_prompt_logprobs,
            logprobs=logprobs,
            return_sampling_log_mass=return_sampling_log_mass,
            images=images,
            prompt_token_ids=prompt_token_ids,
        )

        proto_prompts = Session._prompts_to_proto(prompt_dicts)
        if checkpoint is None:
            model_step = 0
            response = self._rpc_with_retry(
                lambda: self._get_stub().InferenceGenerate(
                    pb2.InferenceGenerateRequest(
                        base_model=base_model,
                        prompts=proto_prompts,
                        metrics_type=metrics_type,
                    ),
                    metadata=self._get_metadata(),
                ),
                context="Pool generate",
            )
        else:
            if isinstance(checkpoint, Checkpoint):
                checkpoint_path, model_step = checkpoint.path, checkpoint.step
            else:
                checkpoint_path, model_step = checkpoint, 0
            response = self._rpc_with_retry(
                lambda: self._get_stub().SampleFromCheckpoint(
                    pb2.SampleFromCheckpointRequest(
                        checkpoint_path=checkpoint_path,
                        base_model=base_model,
                        prompts=proto_prompts,
                        metrics_type=metrics_type,
                    ),
                    metadata=self._get_metadata(),
                ),
                context="Pool sample from checkpoint",
            )
        future_result = self._wait_for_future(response.request_id, timeout=timeout)

        if future_result.WhichOneof("response") != "inference":
            raise RiverError(
                f"Unexpected response type: {future_result.WhichOneof('response')}"
            )

        raw_results = Session._inference_to_dicts(future_result.inference)

        grouped = _group_sample_dicts(
            raw_results,
            num_prompts=len(prompt_list),
            num_samples=num_samples,
            tokenizer=tokenizer,
            max_tokens=max_tokens,
            model_step=model_step,
            request_id=response.request_id,
            return_prompt_logprobs=return_prompt_logprobs,
            return_prompt_token_ids=return_prompt_logprobs,
            return_sampling_log_mass=return_sampling_log_mass,
        )
        return [sample for group in grouped for sample in group]

    def health_check(self) -> bool:
        """Check API health.

        Returns:
            True if healthy
        """
        try:
            req = pb2.HealthCheckRequest()
            response = self._rpc(
                lambda: self._get_stub().HealthCheck(
                    req, metadata=self._get_metadata()
                ),
                context="Health check",
            )
            return response.status == "ok"
        except Exception:
            return False

    def get_capabilities(self) -> list[str]:
        """Get supported model names; preserves the original list-returning API."""
        return list(self.get_server_capabilities().supported_models)

    def get_server_capabilities(
        self, *, model_name: str | None = None, full_weight: bool | None = None
    ) -> ServerCapabilities:
        """Read public feature contracts, optionally for one authorized model.

        This checks protocol support, not current model capacity or queue state.
        Results are fetched fresh so a new run detects an endpoint change.
        Set full_weight to select one training mode; None keeps the endpoint's
        default discovery. Older servers ignore this selection and return their
        existing conservative capabilities. Mode-aware servers advertise
        training_mode_capabilities_v1. Model handles select their mode for you.
        """
        return _fetch_server_capabilities(
            self, model_name=model_name, full_weight=full_weight, timeout=self._timeout
        )

    def _get_server_capabilities(
        self,
        *,
        model_name: str | None,
        full_weight: bool | None,
        timeout: float | None,
    ) -> ServerCapabilities:
        """:meth:`get_server_capabilities` with an explicit RPC timeout."""
        return _fetch_server_capabilities(
            self, model_name=model_name, full_weight=full_weight, timeout=timeout
        )

    # ------------------------------------------------------------------
    # Dedicated streaming deployments (gated; disabled by default)
    # ------------------------------------------------------------------

    def _rest_request(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None,
        context: str,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        deadline: float | None = None,
    ) -> dict[str, Any]:
        """Send one REST call, retrying transient failures.

        ``timeout`` bounds each attempt; ``deadline``, a ``time.monotonic()``
        value, bounds the attempts and the waits between them together.
        """
        read_timeout = timeout if timeout is not None else _STREAM_READ_TIMEOUT_SECS
        headers = {
            **self._http_authorization_headers(),
            "Accept": "application/json",
        }
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = _json.dumps(body).encode("utf-8")
        if method != "GET":
            idempotency_key = idempotency_key or str(uuid.uuid4())
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        request = _UrlRequest(
            f"{self._http_base_url()}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        # Lifecycle retries reuse the same per-call idempotency key.
        # Inference uses the standard OpenAI SDK and its retry policy.
        from http.client import HTTPException
        import random

        def last_attempt(attempt: int, delay: float) -> bool:
            return attempt == 8 or (
                deadline is not None and time.monotonic() + delay >= deadline
            )

        for attempt in range(9):
            delay = min(8.0, 0.5 * 2**attempt) * random.uniform(0.75, 1.0)
            attempt_timeout = read_timeout
            if deadline is not None:
                attempt_timeout = min(read_timeout, deadline - time.monotonic())
                if attempt_timeout <= 0:
                    raise RiverTimeoutError(f"{context} timed out")
            try:
                code, error_headers, raw_body = _http_exchange_by(
                    request, attempt_timeout, deadline
                )
            except RiverTimeoutError:
                raise RiverTimeoutError(f"{context} timed out") from None
            except (URLError, OSError, HTTPException) as error:
                if last_attempt(attempt, delay):
                    raise RiverConnectionError(
                        f"{context} failed", original_error=error
                    ) from error
                time.sleep(delay)
                continue
            if code is None:
                break
            retry_after = error_headers.get("Retry-After") if error_headers else None
            if retry_after is not None:
                try:
                    delay = min(60.0, max(0.0, float(retry_after)))
                except ValueError:
                    pass
            retryable = code in {408, 429, 500, 502, 503, 504}
            if not retryable or last_attempt(attempt, delay):
                raise _http_error(code, raw_body, context) from None
            time.sleep(delay)
        try:
            raw = _json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, _json.JSONDecodeError) as error:
            raise RiverConnectionError(
                f"{context} returned invalid JSON: {error}", original_error=error
            ) from error
        if not isinstance(raw, dict):
            raise RiverConnectionError(f"{context} returned non-object JSON")
        return raw

    def create_deployment(
        self,
        checkpoint: str | Checkpoint | None = None,
        *,
        base_model: str | None = None,
        unified_replicas: int | None = None,
        prefill_replicas: int | None = None,
        decode_replicas: int | None = None,
        name: str | None = None,
        idempotency_key: str | None = None,
        wait: bool = False,
        wait_timeout: float = 1800.0,
        timeout: float | None = None,
    ) -> Deployment:
        """Create a dedicated deployment of a checkpoint or base model.

        Supply exactly one of ``checkpoint`` or ``base_model``. Base-model
        creation requires a server advertising ``base_model_creation``.

        ``name`` is an optional label carried in the deployment's id and URL:
        ``name="reviewer"`` gives an id such as ``dep-reviewer-a1b2c3``
        instead of ``dep-6b6b20bd998f``. It is 1 to 8 characters: a lowercase
        letter, then lowercase letters, digits or single hyphens, not ending
        in a hyphen. It cannot be changed afterwards and need not be unique.
        It appears in URLs, logs and metrics, so do not put a secret in it.
        A server that does not advertise ``naming`` rejects the argument.

        This is a gated feature, disabled by default. Contact River to enable
        dedicated deployments for your team and the checkpoint's base model
        before calling this method. Use a team API key with that access;
        personal API keys cannot create deployments. Installing or upgrading
        the client does not enable access. The server rejects creation when
        the feature is disabled or the required team/model access is absent.

        The checkpoint path may be republished with new weights. New or
        restarted workers load the available weights; serving workers keep
        their loaded adapter. Republishing does not automatically reload the
        fleet or provide an atomic update, including across prefill/decode
        workers. For a consistent update at the same URL, scale all roles to
        zero, wait for workers to drain and stop, finish saving, then restore
        the targets. Use a fresh checkpoint name and a new deployment when
        the old deployment must keep serving during the update.

        Supply exactly one capacity group: ``unified_replicas`` for unified
        serving, or both ``prefill_replicas`` and ``decode_replicas`` for
        prefill/decode disaggregated serving. The topology is inferred from
        the group and is immutable afterwards. The backend selects the
        hardware specification, placement and ports from the checkpoint's
        base model.

        Provisioning is asynchronous: the returned deployment is usually
        ``phase="accepted"``. Use the standard OpenAI client with
        ``base_url=deployment.base_url`` once it is ``ready``; the URL binds
        the checkpoint, so the existing model argument can stay unchanged.
        Pass ``wait=True`` to
        block until it serves (or fails). An ``idempotency_key`` makes a
        retried call return the same accepted deployment; each explicit call
        without one creates a new deployment.
        """
        checkpoint_path = (
            checkpoint.path if isinstance(checkpoint, Checkpoint) else checkpoint
        )
        if (checkpoint_path is None) == (base_model is None):
            raise ValueError("provide exactly one of checkpoint or base_model")
        body: dict[str, Any] = (
            {"base_model": base_model}
            if base_model is not None
            else {"checkpoint": checkpoint_path}
        )
        body.update(
            _deployment_counts_body(unified_replicas, prefill_replicas, decode_replicas)
        )
        if name is not None:
            body["name"] = name
        key = idempotency_key or str(uuid.uuid4())
        raw = self._rest_request(
            "POST",
            "/api/v1/deployments",
            body=body,
            context="Deployment creation",
            idempotency_key=key,
            timeout=timeout,
        )
        deployment = _deployment_from_raw(raw)
        if wait:
            return self.wait_for_deployment(deployment.id, timeout=wait_timeout)
        return deployment

    def get_deployment(
        self, deployment_id: str, *, timeout: float | None = None
    ) -> Deployment:
        """Fetch a deployment by id, including its tombstone after deletion.

        Dedicated deployments are gated and disabled by default. See
        ``create_deployment`` for access requirements.
        """
        raw = self._rest_request(
            "GET",
            f"/api/v1/deployments/{deployment_id}",
            body=None,
            context="Deployment lookup",
            timeout=timeout,
        )
        return _deployment_from_raw(raw)

    def list_deployments(
        self, *, include_deleted: bool = False, timeout: float | None = None
    ) -> list[Deployment]:
        """List the caller's deployments with their per-role replica counts.

        Dedicated deployments are gated and disabled by default. See
        ``create_deployment`` for access requirements.
        """
        query = "?include_deleted=true" if include_deleted else ""
        raw = self._rest_request(
            "GET",
            f"/api/v1/deployments{query}",
            body=None,
            context="Deployment listing",
            timeout=timeout,
        )
        data = raw.get("data")
        if not isinstance(data, list):
            raise RiverConnectionError("Deployment listing returned no 'data' list")
        return [_deployment_from_raw(item) for item in data if isinstance(item, dict)]

    def scale_on_target(
        self,
        deployment_id: str,
        *,
        unified_replicas: int | None = None,
        prefill_replicas: int | None = None,
        decode_replicas: int | None = None,
        idempotency_key: str | None = None,
        timeout: float | None = None,
    ) -> Deployment:
        """Set the absolute desired count of each supplied role.

        Dedicated deployments are gated and disabled by default. Increasing
        capacity, including resuming from zero, requires active access for
        your team and this deployment's base model; contact River to request
        it. Reducing capacity remains available after that access is revoked.

        Omitted roles keep their current target. A unified deployment accepts
        only ``unified_replicas``; a prefill/decode deployment accepts
        ``prefill_replicas`` and/or ``decode_replicas``, and a target with one
        role at zero and the other positive is rejected — scale both to zero
        together to stop, and both up to resume.
        """
        body = _deployment_counts_body(
            unified_replicas, prefill_replicas, decode_replicas
        )
        if not body:
            raise ValueError("supply at least one role count")
        raw = self._rest_request(
            "POST",
            f"/api/v1/deployments/{deployment_id}/scale",
            body=body,
            context="Deployment scale",
            idempotency_key=idempotency_key,
            timeout=timeout,
        )
        return _deployment_from_raw(raw)

    def delete_deployment(
        self,
        deployment_id: str,
        *,
        idempotency_key: str | None = None,
        wait: bool = False,
        wait_timeout: float = 600.0,
        timeout: float | None = None,
    ) -> Deployment:
        """Delete a deployment in any live state; repeating is a no-op success.

        Dedicated deployments are gated and disabled by default. Deleting
        an existing deployment remains available after your team's access
        to create or increase capacity for its model is revoked.
        """
        raw = self._rest_request(
            "DELETE",
            f"/api/v1/deployments/{deployment_id}",
            body=None,
            context="Deployment deletion",
            idempotency_key=idempotency_key,
            timeout=timeout,
        )
        deployment = _deployment_from_raw(raw)
        if wait:
            return self.wait_for_deployment(
                deployment.id, timeout=wait_timeout, until=("deleted",)
            )
        return deployment

    def get_deployment_usage(
        self, deployment_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Requested replica/GPU-hours per role and accepted-operation history.

        Dedicated deployments are gated and disabled by default. See
        ``create_deployment`` for access requirements.
        """
        return self._rest_request(
            "GET",
            f"/api/v1/deployments/{deployment_id}/usage",
            body=None,
            context="Deployment usage",
            timeout=timeout,
        )

    def wait_for_deployment(
        self,
        deployment_id: str,
        *,
        timeout: float = 1800.0,
        poll_interval: float = 5.0,
        until: tuple[str, ...] = ("ready", "degraded"),
    ) -> Deployment:
        """Wait for a requested phase and its serving capacity (or failure).

        Dedicated deployments are gated and disabled by default. See
        ``create_deployment`` for access requirements.

        The default accepts partially available capacity. Pass
        ``until=("ready",)`` to wait for every requested replica to be ready.
        """
        deadline = time.monotonic() + timeout
        while True:
            deployment = self.get_deployment(deployment_id)
            if deployment.phase in until:
                if deployment.phase not in ("ready", "degraded"):
                    return deployment
                if deployment.is_serving and (
                    deployment.phase == "degraded"
                    or all(
                        role.ready >= role.desired
                        for role in deployment.replicas.values()
                    )
                ):
                    return deployment
            if deployment.phase == "failed" or (
                deployment.phase == "deleted" and "deleted" not in until
            ):
                raise RiverError(
                    f"deployment {deployment_id} is {deployment.phase}: "
                    f"{deployment.phase_reason or 'no reason given'}"
                )
            if time.monotonic() >= deadline:
                raise RiverTimeoutError(
                    f"deployment {deployment_id} still {deployment.phase} after {timeout:.0f}s"
                )
            time.sleep(poll_interval)

    def chat_complete(
        self,
        messages: list[dict],
        *,
        base_model: str,
        timeout: float | None = None,
        **kwargs,
    ) -> ChatCompleteResult:
        """Chat completion from a base model (no LoRA).

        Builds an OpenAI-format request body and sends it through the
        gRPC ``ChatCompleteFromBase`` RPC.

        Args:
            messages: OpenAI-format messages list.
            base_model: Base model name for routing.
            timeout: Timeout in seconds.
            **kwargs: Extra fields for the OpenAI request body
                (e.g. ``max_tokens``, ``temperature``).

        Returns:
            ChatCompleteResult with response_json and status_code.
        """
        import json

        if kwargs.get("stream"):
            raise ValueError(
                "Queued chat does not support streaming. Use create_deployment() "
                "and the OpenAI client with deployment.base_url."
            )

        timeout = timeout if timeout is not None else self._timeout
        request_body = {"model": base_model, "messages": messages, **kwargs}

        req = pb2.ChatCompleteFromBaseRequest(
            base_model=base_model,
            request_json=json.dumps(request_body),
        )
        response = self._rpc_with_retry(
            lambda: self._get_stub().ChatCompleteFromBase(
                req, metadata=self._get_metadata()
            ),
            context="Chat completion (base)",
        )
        result = self._wait_for_future(response.request_id, timeout=timeout)

        if result.WhichOneof("response") != "chat_complete":
            raise RiverError(
                f"Unexpected response type: {result.WhichOneof('response')}"
            )

        return ChatCompleteResult(
            response_json=result.chat_complete.response_json,
            status_code=result.chat_complete.status_code,
        )

    def chat_complete_from_checkpoint(
        self,
        messages: list[dict],
        *,
        checkpoint_path: str,
        base_model: str = "",
        timeout: float | None = None,
        **kwargs,
    ) -> ChatCompleteResult:
        """Chat completion from a saved checkpoint.

        Args:
            messages: OpenAI-format messages list.
            checkpoint_path: ``river://`` checkpoint path.
            base_model: Base model name (optional; resolved from DB if empty).
            timeout: Timeout in seconds.
            **kwargs: Extra fields for the OpenAI request body.

        Returns:
            ChatCompleteResult with response_json and status_code.
        """
        import json

        if kwargs.get("stream"):
            raise ValueError(
                "chat_complete_from_checkpoint does not stream. To receive the "
                "completion as one streamed chunk, call the OpenAI client at the "
                "River base URL with model=checkpoint_path and stream=True; for "
                "token streaming, use create_deployment() and deployment.base_url."
            )

        timeout = timeout if timeout is not None else self._timeout
        model = base_model or checkpoint_path
        request_body = {"model": model, "messages": messages, **kwargs}

        req = pb2.ChatCompleteFromCheckpointRequest(
            checkpoint_path=checkpoint_path,
            base_model=base_model,
            request_json=json.dumps(request_body),
        )
        response = self._rpc_with_retry(
            lambda: self._get_stub().ChatCompleteFromCheckpoint(
                req, metadata=self._get_metadata()
            ),
            context="Chat completion (checkpoint)",
        )
        result = self._wait_for_future(response.request_id, timeout=timeout)

        if result.WhichOneof("response") != "chat_complete":
            raise RiverError(
                f"Unexpected response type: {result.WhichOneof('response')}"
            )

        return ChatCompleteResult(
            response_json=result.chat_complete.response_json,
            status_code=result.chat_complete.status_code,
        )

    def chat_complete_from_training(
        self,
        messages: list[dict],
        *,
        model_id: str,
        timeout: float | None = None,
        **kwargs,
    ) -> ChatCompleteResult:
        """Chat completion from in-memory training weights.

        Args:
            messages: OpenAI-format messages list.
            model_id: Training model ID (e.g. ``session_id:model:seq``).
            timeout: Timeout in seconds.
            **kwargs: Extra fields for the OpenAI request body.

        Returns:
            ChatCompleteResult with response_json and status_code.
        """
        import json

        if kwargs.get("stream"):
            raise ValueError(
                "Queued chat does not support streaming. Use create_deployment() "
                "and the OpenAI client with deployment.base_url."
            )

        timeout = timeout if timeout is not None else self._timeout
        request_body = {"model": model_id, "messages": messages, **kwargs}

        req = pb2.ChatCompleteFromTrainingRequest(
            model_id=model_id,
            request_json=json.dumps(request_body),
        )
        response = self._rpc_with_retry(
            lambda: self._get_stub().ChatCompleteFromTraining(
                req, metadata=self._get_metadata()
            ),
            context="Chat completion (training)",
        )
        result = self._wait_for_future(
            response.request_id,
            timeout=timeout,
            model_id=model_id,
        )

        if result.WhichOneof("response") != "chat_complete":
            raise RiverError(
                f"Unexpected response type: {result.WhichOneof('response')}"
            )

        return ChatCompleteResult(
            response_json=result.chat_complete.response_json,
            status_code=result.chat_complete.status_code,
        )

    def close(self) -> None:
        """Close connections after any started image uploads finish.

        Then delivers metrics that models still buffer, for up to 30 seconds.
        """
        self._image_uploads.close()
        self._image_cache.cleanup()
        if self._session_channel is not None:
            self._session_channel.close()
            self._session_channel = None
            self._session_stub = None
        if self._channel is not None:
            self._channel.close()
            self._channel = None
            self._stub = None
        # Rust's upload connections close once no upload holds them.
        self._native_uploader = None
        for channel in self._upload_channels:
            channel.close()
        self._upload_channels = []
        self._upload_stubs = []
        with self._heartbeat_lock:
            self._reset_heartbeat_channel()
        with self._metric_writers_lock:
            writers = list(self._metric_writers)
        _run_metrics.drain(writers)

    def _register_metric_writer(self, writer: _run_metrics._RunMetrics) -> None:
        """Track a model's metrics writer so ``close()`` can deliver its metrics."""
        with self._metric_writers_lock:
            self._metric_writers.add(writer)


def _submit_independent_samples(session, *args, **kwargs):
    source, options, finish = _prepare_independent_samples(session, *args, **kwargs)
    return finish(submit_batch(session, source, **options))


def _native_sampling_session(call: partial) -> Session | None:
    """The session behind a native ``submit_sampling_batch``, else None.

    Checks the actual callable, not an attribute forwarded by a proxy or
    inherited by a subclass: overrides may enforce budgets or other policy.
    """
    method = call.func
    if call.args or getattr(method, "__func__", None) not in (
        Model.submit_sampling_batch,
        Session.submit_sampling_batch,
    ):
        return None
    owner = method.__self__
    return owner._session if isinstance(owner, Model) else owner


def _sampling_transport(submit) -> TransportOptions:
    """The transport options of the client behind a sampler's submission."""
    session = None if submit is None else _native_sampling_session(partial(submit))
    return TransportOptions() if session is None else session._client.transport


def _model_input_lists(model_input):
    """``model_input`` with text tokens as lists of ints.

    The RL engine keeps prompt tokens as arrays. A sampler other than River's
    own receives them as lists, the form ``model_input`` chunks document.
    """

    def lists(chunks):
        return [
            {**chunk, "tokens": chunk["tokens"].tolist()}
            if isinstance(chunk.get("tokens"), np.ndarray)
            else chunk
            for chunk in chunks
        ]

    if not model_input:
        return model_input
    if isinstance(model_input[0], dict):
        return lists(model_input)
    return [lists(chunks) for chunks in model_input]


async def _submit_sampling_batch_async(
    submit,
    collector,
    *,
    report_submitted_ids=True,
    routing_chunks_negotiated=False,
    **kwargs,
):
    """Submit through ``collector``; River's own sampler builds off the loop.

    ``report_submitted_ids=False`` leaves ``Sample.prompt_token_ids`` unset on
    routing samples that the server did not echo, for a caller that already
    holds each prompt: those ids would be a copy of what it submitted.
    ``routing_chunks_negotiated`` says the caller checked the model's
    ``routing_chunks_v1`` feature itself, so River's sampler does not.
    """
    call = partial(submit, **kwargs)
    session = _native_sampling_session(call)
    loop = asyncio.get_running_loop()
    if session is None:

        def submit_lists():
            if kwargs.get("model_input") is None:
                return submit(**kwargs)
            lists = _model_input_lists(kwargs["model_input"])
            return submit(**{**kwargs, "model_input": lists})

        return await loop.run_in_executor(collector.executor, submit_lists)
    owner = call.func.__self__
    prepare = partial(
        _prepare_independent_samples,
        session,
        **({"model": owner} if isinstance(owner, Model) else {}),
        **call.keywords,
        report_submitted_ids=report_submitted_ids,
        routing_chunks_negotiated=routing_chunks_negotiated,
    )

    def build():
        # Off the event loop: the envelope holds every prompt's token ids.
        source, options, finish = prepare()
        return _submission_request(source, **options), options["timeout"], finish

    request, timeout, finish = await loop.run_in_executor(collector.executor, build)
    return finish(await collector._submit(session, request, timeout=timeout))


def _prepare_independent_samples(
    session,
    prompts=None,
    *,
    model=None,
    base_model=None,
    checkpoint=None,
    num_samples=1,
    max_tokens=256,
    temperature=1.0,
    top_p=1.0,
    top_k=-1,
    stop=None,
    seed=None,
    seeds=None,
    return_prompt_logprobs=False,
    return_prompt_token_ids=False,
    logprobs=None,
    return_sampling_log_mass=False,
    return_expert_routing=False,
    routing_start=None,
    routing_key=None,
    images=None,
    prompt_token_ids=None,
    model_input=None,
    tokenizer=None,
    idempotency_key=None,
    pinned_policy_id=None,
    policy_selection="ordered",
    retained_kv_groups=None,
    kv_cache_policy=None,
    metrics_type="",
    timeout=_DEFAULT_TIMEOUT_SECS,
    poll_interval=0.1,
    report_submitted_ids=True,
    routing_chunks_negotiated=False,
):
    deadline = time.monotonic() + timeout
    if not 0 < poll_interval < float("inf"):
        raise ValueError("poll_interval must be finite and positive")
    tokenizer = (
        model._tokenizer
        if model is not None
        else load_tokenizer(tokenizer, base_model=base_model)
    )
    prompts, prompt_token_ids, images = _resolve_model_input(
        model_input,
        prompts=prompts,
        prompt_token_ids=prompt_token_ids,
        images=images,
        tokenizer=tokenizer,
    )
    prompt_list, prompt_dicts = _build_sample_prompt_dicts(
        prompts,
        num_samples=num_samples,
        max_tokens=max_tokens,
        temperature=temperature,
        top_p=top_p,
        top_k=top_k,
        stop=stop,
        seed=seed,
        seeds=seeds,
        return_prompt_logprobs=return_prompt_logprobs,
        logprobs=logprobs,
        return_sampling_log_mass=return_sampling_log_mass,
        images=images,
        return_expert_routing=return_expert_routing,
        routing_start=routing_start,
        routing_key=routing_key,
        prompt_token_ids=prompt_token_ids,
        # Lowering model_input checked every id already.
        prompt_token_ids_validated=model_input is not None,
        return_prompt_token_ids=return_prompt_token_ids,
    )
    if len(prompt_dicts) != len(prompt_list) * num_samples:
        raise ValueError("Invalid sample grid")
    routing_starts = _routing_starts(prompt_dicts)
    # A rollout engine negotiated chunks when it started and reads every
    # reply for what was stored, so it is not asked again here.
    if routing_starts is not None and not routing_chunks_negotiated:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RiverTimeoutError("Sampling timed out before submission")
        if model is not None:
            session._require_routing_chunks(
                model.base_model, partial(model._server_capabilities, timeout=remaining)
            )
        else:
            session._require_routing_chunks(
                base_model,
                partial(
                    session._client._get_server_capabilities,
                    model_name=base_model,
                    full_weight=None,
                    timeout=remaining,
                ),
            )
    submitted_prompt_token_ids = _routing_prompt_token_ids(
        prompt_dicts, return_expert_routing and report_submitted_ids
    )
    # Build the source inside the submission envelope: prompts carry long
    # token lists, and nesting a finished message copies all of them.
    envelope = pb2.SubmitSamplingBatchRequest()
    if model is not None:
        source = envelope.training
        source.MergeFrom(
            pb2.SampleFromTrainingRequest(
                model_id=model._model_id, metrics_type=metrics_type
            )
        )
    elif checkpoint is not None:
        path = checkpoint.path if isinstance(checkpoint, Checkpoint) else checkpoint
        source = envelope.checkpoint
        source.MergeFrom(
            pb2.SampleFromCheckpointRequest(
                checkpoint_path=path, base_model=base_model, metrics_type=metrics_type
            )
        )
    else:
        source = envelope.base
        source.MergeFrom(
            pb2.InferenceGenerateRequest(
                base_model=base_model, metrics_type=metrics_type
            )
        )
    session._prompts_to_proto(prompt_dicts, into=source.prompts)
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise RiverTimeoutError("Sampling timed out before submission")
    options = dict(
        timeout=remaining,
        idempotency_key=idempotency_key,
        pinned_policy_id=pinned_policy_id,
        policy_selection=policy_selection,
        retained_kv_groups=retained_kv_groups,
        kv_cache_policy=kv_cache_policy,
        envelope=envelope,
    )

    def finish(request_ids):
        # Keep the legacy local step estimate; Sample.policy_version carries the
        # authoritative execution identity returned by the server.
        model_step = (
            model._step
            if model is not None
            else checkpoint.step
            if isinstance(checkpoint, Checkpoint)
            else 0
        )

        def parse_result(index, response):
            return _group_sample_dicts(
                session._inference_to_dicts(response),
                num_prompts=1,
                num_samples=1,
                tokenizer=tokenizer,
                max_tokens=max_tokens,
                model_step=model_step,
                request_id=request_ids[index],
                return_prompt_logprobs=return_prompt_logprobs,
                return_prompt_token_ids=return_prompt_token_ids
                or return_prompt_logprobs,
                return_sampling_log_mass=return_sampling_log_mass,
                submitted_prompt_token_ids=(
                    None
                    if submitted_prompt_token_ids is None
                    else [submitted_prompt_token_ids[index]]
                ),
                routing_starts=(
                    None if routing_starts is None else [routing_starts[index]]
                ),
            )[0][0]

        return PendingSamplingBatch(
            request_ids=request_ids,
            _session=session,
            _deadline=deadline,
            _parse_result=parse_result,
            _num_samples=num_samples,
            _model_id=model._model_id if model is not None else None,
            _poll_interval=poll_interval,
        )

    return source, options, finish

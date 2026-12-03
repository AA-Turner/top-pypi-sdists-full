"""Type definitions for River client."""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from concurrent.futures import Executor
from dataclasses import dataclass, field
from typing import Any, Callable
import uuid

import numpy as np


@dataclass(frozen=True)
class ServerCapabilities:
    """Supported public protocols and model names, without server internals."""

    supported_models: tuple[str, ...]
    features: frozenset[str]
    model_features: dict[str, frozenset[str]] = field(default_factory=dict)

    def require_model(self, model: str, *features: str) -> None:
        self.require(*features)
        missing = sorted(set(features) - self.model_features.get(model, frozenset()))
        if missing:
            raise RiverError(
                f"Model {model!r} does not support required features: "
                + ", ".join(missing)
                + ". Choose a compatible model or change the rollout configuration."
            )

    def require(self, *features: str) -> None:
        missing = sorted(set(features) - self.features)
        if missing:
            raise RiverError(
                "This API endpoint does not support required features: "
                + ", ".join(missing)
                + ". Use a compatible endpoint or contact River support."
            )


@dataclass
class LoraConfig:
    """LoRA adapter configuration."""

    rank: int = 16
    train_attn: bool = True
    train_mlp: bool = True
    train_unembed: bool = False
    seed: int | None = None
    # LoRA scaling: updates are multiplied by alpha / rank. None keeps the
    # server default, 2 * rank.
    alpha: float | None = None


@dataclass(frozen=True)
class TrainingDataArtifact:
    """Source bytes and expected digest for server-side integrity verification.

    The API hashes ``content`` itself and retains only the resulting manifest.
    Callers should verify their source files locally before constructing these
    objects, then bind the returned :class:`TrainingDataAttestation` to the
    model they create.
    """

    name: str
    expected_sha256: str
    content: bytes


@dataclass(frozen=True)
class AttestedTrainingDataArtifact:
    """Server-observed source-artifact digest and size."""

    name: str
    sha256: str
    size_bytes: int


@dataclass(frozen=True)
class TrainingDataAttestation:
    """A server-verified source-artifact manifest bound to one session."""

    training_data_attestation_id: str
    artifacts: list[AttestedTrainingDataArtifact]


@dataclass(frozen=True, eq=False)
class TopLogprobs:
    """Top-K alternatives as two read-only arrays of shape ``[positions, K]``.

    ``token_ids`` uses int32 and ``logprobs`` uses float32. Candidates retain
    server order. Missing candidates are padded with ID -1 and logprob -inf;
    the first prompt position has no predecessor and is entirely padding.
    Decode IDs with the model's tokenizer when candidate text is needed.

    Mutable inputs are copied; contiguous read-only arrays may be shared.
    """

    token_ids: np.ndarray
    logprobs: np.ndarray

    def __post_init__(self):
        ids = np.asarray(self.token_ids)
        probabilities = np.asarray(self.logprobs)
        if ids.ndim != 2 or probabilities.shape != ids.shape:
            raise ValueError("top-K arrays must have matching [positions, K] shapes")
        if (
            ids.dtype.kind not in "iu"
            or np.any(ids < -1)
            or np.any(ids > np.iinfo(np.int32).max)
        ):
            raise ValueError("top-K token IDs must be int32 values or padding -1")
        for name, array, dtype in (
            ("token_ids", ids, np.int32),
            ("logprobs", probabilities, np.float32),
        ):
            if (
                array.dtype != dtype
                or array.flags.writeable
                or not array.flags.c_contiguous
            ):
                array = np.array(array, dtype=dtype, order="C", copy=True)
            array.flags.writeable = False
            object.__setattr__(self, name, array)

    @classmethod
    def _from_packed(
        cls, token_ids: bytes, logprobs: bytes, shape: tuple[int, int]
    ) -> TopLogprobs:
        """View server-owned packed storage without revalidating its contents."""
        result = object.__new__(cls)
        object.__setattr__(
            result, "token_ids", np.frombuffer(token_ids, dtype="<i4").reshape(shape)
        )
        object.__setattr__(
            result, "logprobs", np.frombuffer(logprobs, dtype="<f4").reshape(shape)
        )
        return result

    def __len__(self):
        return self.token_ids.shape[0]

    @property
    def width(self) -> int:
        return self.token_ids.shape[1]


@dataclass
class ExpertRouting:
    """Captured MoE expert routing for one sample.

    Populated when the caller passed ``return_expert_routing=True`` on
    the sample request and routing capture was available.

    To enable router replay / flip-rate metrics, splat the canonical
    per-datum keys via ``Sample.routing_datum_keys()`` rather than
    building them by hand:

        datum = {..., **sample.routing_datum_keys(required=True)}

    Current servers return routing captures as an opaque ``handle``; the
    splat yields ``expert_routing_handle``. ``topk_ids`` is retained for
    inspection and proto round-trip compatibility only; replay always
    recomputes the routing weights in the trainer.

    The shape header fields (``num_decoder_layers`` / ``top_k`` /
    ``layer_indices``) are *informational only* and let the user inspect
    capture metadata.

    Byte layout (when ids are present): ``[num_tokens, num_decoder_layers,
    top_k]`` row-major int16 little-endian. ``num_tokens = seqlen - 1``
    because routing capture omits the trailing position.

    A request sampled with ``routing_start`` stores a chunk instead: the rows
    of positions ``[chunk_start, chunk_start + num_tokens)`` of its sequence.
    ``chunk_start`` is ``None`` for a capture of the whole sequence. Pass
    ``end`` as the next turn's ``routing_start`` and build the datum keys of
    the whole conversation with :func:`routing_chunk_datum_keys`.
    """

    # Authoritative — the wire bytes themselves.
    topk_ids: bytes = b""
    # Informational shape header (see class docstring).
    num_tokens: int = 0
    num_decoder_layers: int = 0
    top_k: int = 0
    layer_indices: list[int] = field(default_factory=list)
    # Opaque, server-minted routing reference. The client round-trips just this
    # handle when routing replay or routing metrics are enabled.
    handle: str = ""
    # First position of a chunk; None when the capture covers the sequence.
    chunk_start: int | None = None
    # Informational: leading rows the server read from its cache.
    cached_rows: int = 0

    @property
    def skipped(self) -> bool:
        """Whether the server stored no rows for this request.

        A server that skips captures for some turns returns a handle that
        marks the skip. Training with it uses trainer-computed routing.
        """
        return _skipped_routing_handle(self.handle)

    @property
    def end(self) -> int | None:
        """The position after the last stored row, or ``None`` when the
        server stored no rows. The next turn's ``routing_start``."""
        if not self.handle or self.skipped:
            return None
        return (self.chunk_start or 0) + self.num_tokens


# The model feature a server lists when it stores routing chunks.
_ROUTING_CHUNKS_FEATURE = "routing_chunks_v1"
_ROUTING_CHUNK_LIST_PREFIX = b"rtc1:"
# The server admits at most this many chunks for one datum.
_MAX_ROUTING_CHUNKS = 8192
# A single handle's limit, and the bytes of the longest chunk list: the
# prefix, 36-character handles and the commas between them.
_MAX_ROUTING_HANDLE_BYTES = 4096
_MAX_ROUTING_CHUNK_LIST_BYTES = (
    len(_ROUTING_CHUNK_LIST_PREFIX) + 37 * _MAX_ROUTING_CHUNKS - 1
)


def _skipped_routing_handle(handle: str) -> bool:
    """Whether ``handle`` marks a capture the server chose not to store."""
    try:
        raw = uuid.UUID(handle).bytes
    except (ValueError, AttributeError, TypeError):
        return False
    return raw[:4] == b"RTSK" and raw[6] >> 4 == 8


def _restore_chunk_start(
    routing: ExpertRouting | None,
    sent: int | str | None,
    prompt_tokens: int,
    generated: int,
) -> ExpertRouting | None:
    """Give a chunk back the start that an API replica which predates the
    field dropped from its reply.

    ``sent`` is the request's ``routing_start``. The chunk that was asked
    for holds exactly the rows from that start to the end of the sequence,
    which the reply's own ``prompt_tokens`` and row count confirm. A reply
    that does not fit is left alone: it is a whole-sequence or skipped
    capture from a sampler that predates chunks.
    """
    if (
        routing is None
        or sent is None
        or routing.chunk_start is not None
        or routing.end is None
        or prompt_tokens <= 0
    ):
        return routing
    rows = prompt_tokens + generated - 1
    start = prompt_tokens - 1 if sent == "generated" else sent
    # At 0 the chunk is the whole sequence, which is how it already reads.
    if 0 < start and routing.num_tokens == rows - start:
        routing.chunk_start = start
    return routing


def _routing_handle_value(handles: list[str]) -> bytes:
    """The ``expert_routing_handle`` value for an ordered list of captures
    that together cover a datum: one handle as it is, several as a list."""
    if len(handles) == 1:
        return handles[0].encode("utf-8")
    return _ROUTING_CHUNK_LIST_PREFIX + ",".join(handles).encode("utf-8")


def _routing_chunk_list_bytes(value) -> int:
    """The length of an ``expert_routing_handle`` datum value that is a
    chunk list; 0 for a single handle or anything else."""
    if isinstance(value, str):
        value = value.encode("utf-8")
    elif isinstance(value, np.ndarray):
        value = value.tobytes()
    elif isinstance(value, (bytearray, memoryview)):
        value = bytes(value)
    if isinstance(value, bytes) and value.startswith(_ROUTING_CHUNK_LIST_PREFIX):
        return len(value)
    return 0


def _tile_routing(captures: Iterable[tuple[str, int, int | None]]):
    """Order ``(handle, num_tokens, chunk_start)`` captures of one sequence
    into the handles that cover it from position 0.

    Returns ``(handles, end)``: the rows ``[0, end)`` are covered. A capture
    of the whole sequence replaces everything before it, a skipped capture
    adds nothing, and a chunk must start where the coverage ends. Returns
    ``None`` when a chunk does not, because the result would replay rows at
    the wrong positions.
    """
    handles: list[str] = []
    end = 0
    for handle, num_tokens, chunk_start in captures:
        if chunk_start is None:
            if not _skipped_routing_handle(handle):
                handles, end = [handle], num_tokens
        elif chunk_start == end:
            handles.append(handle)
            end += num_tokens
        else:
            return None
    return handles, end


@dataclass(frozen=True)
class PolicyVersion:
    """Server identity of a committed logical weight state (not a byte hash)."""

    id: str
    lineage_id: str
    step: int
    parent_id: str | None = None

    @classmethod
    def from_proto(cls, value):
        if value is None or not value.id:
            return None
        return cls(value.id, value.lineage_id, value.step, value.parent_id or None)


@dataclass(frozen=True)
class PolicySpan:
    """Policy of generated tokens up to exclusive offset ``end``."""

    end: int
    policy_version: PolicyVersion

    def __post_init__(self):
        if isinstance(self.policy_version, dict):
            object.__setattr__(
                self, "policy_version", PolicyVersion(**self.policy_version)
            )
        if self.end <= 0 or self.policy_version is None:
            raise ValueError("a policy span needs a positive end and a policy")


@dataclass
class Sample:
    """A generated sample.

    ``tokens`` contains generated token IDs when the response includes them;
    older responses may fall back to retokenizing ``text`` client-side.

    ``prompt_token_ids`` / ``top_logprobs`` / ``prompt_top_logprobs`` are
    ``None`` when the server did not provide them or the feature was not
    requested. ``prompt_token_ids`` comes back with ``return_prompt_token_ids``
    or ``return_prompt_logprobs``; routing samples
    (``return_expert_routing``) of token-form prompts without images also
    report their submitted IDs. Routing alone does not echo text or image
    prompts' IDs.

    ``expert_routing`` is populated when ``return_expert_routing=True``
    was passed on the request.

    ``metrics`` carries per-result scalar metrics; empty unless the
    originating request passed a recognized ``metrics_type`` token.
    """

    tokens: list[int]
    text: str
    logprobs: list[float]
    stop_reason: str  # "length", "stop", "eos"
    model_step: int  # Legacy submit-time estimate; use policy_version for RL.
    prompt_logprobs: list[float] | None = None
    request_id: str = ""  # River API operation ID for debugging
    prompt_token_ids: list[int] | None = None
    # Top-K alternatives at each output / prompt position, when the caller
    # set ``logprobs=K`` on the request. ``None`` when unused or unavailable.
    top_logprobs: TopLogprobs | None = None
    prompt_top_logprobs: TopLogprobs | None = None
    # Read-only float64 log masses aligned with ``logprobs`` when the caller
    # set ``return_sampling_log_mass=True``; ``exp(logprob - log_mass)`` is
    # the token's probability under the sampled (filtered) distribution.
    sampling_log_masses: np.ndarray | None = None
    expert_routing: ExpertRouting | None = None
    # Per-result scalar metrics (see class docstring). Empty dict when the
    # request carried no recognized ``metrics_type`` token.
    metrics: dict[str, float] = field(default_factory=dict)

    # False when legacy sampling reconstructed ids or padded missing logprobs.
    # High-level RL refuses these samples rather than training on token skew.
    token_data_is_exact: bool = True
    policy_version: PolicyVersion | None = None
    policy_spans: list[PolicySpan] = field(default_factory=list)
    # Acknowledges the retained-KV mode, including on a cold cache miss.
    kv_cache_policy_version: PolicyVersion | None = None
    retained_kv: bool = False
    cached_prompt_tokens: int = 0
    prompt_tokens: int = 0

    def routing_datum_keys(self, *, required: bool = False) -> dict[str, bytes | str]:
        """Return the per-datum keys to splat into a ``forward_backward``
        datum when enabling ``force_routing_replay`` or
        ``compute_expert_flip_metric``.

        Returns an empty dict when this sample carries no routing capture and
        ``required`` is false. Raises ``ValueError`` when ``required`` is true
        and no routing handle is available.

        Example::

            data = []
            for sample in samples:
                datum = {
                    "input_ids": ...,
                    "advantages": ...,
                    **sample.routing_datum_keys(required=True),
                }
                data.append(datum)
        """
        if self.expert_routing is None:
            if required:
                raise ValueError(
                    "Sample has no MoE routing capture. Routing replay requires an "
                    "MoE model; sample with return_expert_routing=True before using "
                    "force_routing_replay or compute_expert_flip_metric."
                )
            return {}
        er = self.expert_routing
        if er.handle:
            return {"expert_routing_handle": er.handle.encode("utf-8")}
        if required:
            raise ValueError(
                "Sample has no MoE routing replay handle. Routing replay requires "
                "an MoE model and a current River API server; sample with "
                "return_expert_routing=True before using force_routing_replay or "
                "compute_expert_flip_metric."
            )
        return {}


def routing_chunk_datum_keys(samples: Iterable[Sample]) -> dict[str, bytes]:
    """Return the per-datum routing keys for one conversation whose turns
    were sampled with ``routing_start``.

    ``samples`` are the conversation's samples in the order they were
    generated. Each stored the rows after the previous one: the first was
    sampled with ``routing_start=0`` and every later one with the previous
    sample's ``expert_routing.end``. Splat the result into the datum that
    holds the whole conversation, as with :meth:`Sample.routing_datum_keys`::

        start, samples = 0, []
        for prompt_ids in turns:
            sample = model.sample(
                prompt_token_ids=prompt_ids,
                return_expert_routing=True,
                routing_start=start,
            )[0][0]
            samples.append(sample)
            if sample.expert_routing.end is not None:
                start = sample.expert_routing.end
        datum = {"input_ids": ..., **routing_chunk_datum_keys(samples)}

    The server checks that the chunks cover the datum exactly, and admits at
    most 8192 chunks for one datum; a longer conversation raises. When the
    server stored no rows for the last sample, the result is that sample's
    handle, and the datum trains with trainer-computed routing where the
    request allows it (``allow_routing_fallback``). Raises ``ValueError``
    when a sample has no routing capture, or when the chunks leave a gap or
    overlap.
    """
    captures = []
    for index, sample in enumerate(samples):
        routing = sample.expert_routing
        if routing is None or not routing.handle:
            raise ValueError(
                f"sample {index} has no routing capture; sample every turn "
                "with return_expert_routing=True"
            )
        captures.append((routing.handle, routing.num_tokens, routing.chunk_start))
    if captures and _skipped_routing_handle(captures[-1][0]):
        return {"expert_routing_handle": captures[-1][0].encode("utf-8")}
    tiled = _tile_routing(captures)
    if tiled is None:
        raise ValueError(
            "routing chunks leave a gap or overlap; sample each turn with "
            "routing_start set to the previous sample's expert_routing.end"
        )
    handles, _ = tiled
    if not handles:
        raise ValueError("no sample stored routing rows")
    if len(handles) > _MAX_ROUTING_CHUNKS:
        raise ValueError(
            f"{len(handles)} routing chunks exceed the {_MAX_ROUTING_CHUNKS} a "
            "datum may list; train this datum without routing keys"
        )
    return {"expert_routing_handle": _routing_handle_value(handles)}


@dataclass
class ForwardResult:
    """Result of forward or forward_backward pass."""

    metrics: dict[str, float]  # e.g., {"loss": 2.3, "tokens": 1024}
    logprobs: list | None = None  # Per-sample logprobs (list of numpy arrays), or None


@dataclass
class OptimStepResult:
    """Result of an optimizer step."""

    metrics: dict[str, float]  # e.g., {"step": 1, "lr": 1e-4, "grad_norm": 0.42}
    policy_version: PolicyVersion | None = None


@dataclass
class PendingOp:
    """A submitted but not-yet-resolved async operation.

    Returned by ``Model.submit_forward_backward()``, ``Model.submit_optim_step()``,
    and ``Model.submit_save_weights()``. Call ``.result()`` to block until complete.
    """

    request_id: str
    _session: Any  # Session reference (for polling)
    _model_id: str
    _parse_result: Callable[[Any], ForwardResult | OptimStepResult | Checkpoint]
    _timeout: float = 1800.0

    def result(
        self,
        *,
        before_poll: Callable[[], None] | None = None,
    ) -> ForwardResult | OptimStepResult | Checkpoint:
        """Block until the operation completes and return the result."""
        kwargs: dict[str, Any] = {}
        if before_poll is not None:
            kwargs["before_poll"] = before_poll
        raw = self._session._wait_for_future(
            self.request_id,
            timeout=self._timeout,
            model_id=self._model_id,
            **kwargs,
        )
        return self._parse_result(raw)


@dataclass
class PendingSample:
    """A submitted but not-yet-resolved sampling operation."""

    request_id: str
    _session: Any
    _timeout: float
    _poll_interval: float
    _parse_result: Callable[[Any], list[list[Sample]]]
    _model_id: str | None = None

    def result(
        self,
        *,
        retry_connection_errors: bool = True,
        before_poll: Callable[[], None] | None = None,
    ) -> list[list[Sample]]:
        """Block until sampling completes and return grouped samples.

        ``retry_connection_errors=False`` exposes the first RetrieveFuture
        transport failure to callers that own a sealed retry policy.
        """
        kwargs: dict[str, Any] = {}
        if not retry_connection_errors:
            kwargs["retry_connection_errors"] = False
        if before_poll is not None:
            kwargs["before_poll"] = before_poll
        raw = self._session._wait_for_future(
            self.request_id,
            timeout=self._timeout,
            poll_interval=self._poll_interval,
            model_id=self._model_id,
            **kwargs,
        )
        return self._decode_result(raw)

    async def result_async(
        self,
        *,
        executor: Executor | None = None,
        retry_connection_errors: bool = True,
        before_poll: Callable[[], None] | None = None,
    ) -> list[list[Sample]]:
        """Wait with bounded RPC workers, releasing them between polls.

        Pass a shared executor to bound simultaneous RPCs and result decoding
        independently from the number of outstanding sampling operations.
        """
        raw = await self._session._wait_for_future_async(
            self.request_id,
            timeout=self._timeout,
            poll_interval=self._poll_interval,
            model_id=self._model_id,
            retry_connection_errors=retry_connection_errors,
            before_poll=before_poll,
            executor=executor,
        )
        return await asyncio.get_running_loop().run_in_executor(
            executor, self._decode_result, raw
        )

    def _decode_result(self, raw):
        if raw.WhichOneof("response") != "inference":
            raise RiverError(f"Unexpected response type: {raw.WhichOneof('response')}")
        return self._parse_result(raw.inference)


@dataclass
class ChatCompleteResult:
    """Result of a chat completion request."""

    response_json: str  # Full OpenAI-format response body (JSON string)
    status_code: int  # HTTP status code from the inference backend


@dataclass
class DeploymentReplicas:
    """Desired, allocated, ready and pending counts for one role of a deployment.

    ``pending`` are allocated replicas the cell cannot place yet (no capacity).
    """

    desired: int
    allocated: int
    ready: int
    pending: int = 0


@dataclass
class Deployment:
    """A dedicated streaming deployment: one checkpoint on its own engines.

    Dedicated deployments are gated and disabled by default. Contact River
    to enable access for your team and base model before creating capacity.

    ``base_url`` binds the checkpoint when used with the standard OpenAI
    client, so its existing model argument can stay unchanged. ``model`` is
    the deployment identity (equal to ``id``), also accepted by global /v1.
    ``replicas`` is keyed by role: ``unified`` for unified serving, ``prefill``
    and ``decode`` for disaggregated serving. ``phase`` is one of
    ``accepted``, ``provisioning``, ``ready``, ``degraded``, ``unavailable``,
    ``scaled_to_zero``, ``failed``, ``deleting``, ``deleted``.
    """

    id: str
    model: str
    base_url: str
    checkpoint: str
    base_model: str
    topology: str  # "unified" or "prefill_decode"
    replicas: dict[str, DeploymentReplicas]
    phase: str
    created_at: str
    updated_at: str
    phase_reason: str | None = None
    operation_id: str | None = None
    deleted_at: str | None = None

    @property
    def is_serving(self) -> bool:
        # A scale acceptance updates desired counts before reconciliation
        # updates the observed phase. Zero targets close admission immediately.
        return (
            self.phase in ("ready", "degraded")
            and bool(self.replicas)
            and all(
                role.desired > 0 and role.ready > 0 for role in self.replicas.values()
            )
        )

    @property
    def is_terminal(self) -> bool:
        return self.phase in ("deleted", "failed")


@dataclass
class Checkpoint:
    """A saved model checkpoint."""

    path: str  # river://run-id/weights/name
    step: int
    checkpoint_type: str  # "training", "inference" or "publish"
    policy_version: PolicyVersion | None = None

    def __post_init__(self):
        if isinstance(self.policy_version, dict):
            self.policy_version = PolicyVersion(**self.policy_version)


@dataclass(frozen=True)
class ImportReport:
    """How an imported adapter mapped onto the trainer's LoRA modules."""

    # Trainer LoRA modules the adapter supplied weights for.
    covered_modules: int
    # Active trainer LoRA modules the adapter did not cover; they start at
    # the identity (B = 0) and train from there.
    newly_trained_modules: int
    # Adapter modules dropped because the trainer cannot train them (only
    # when loaded with drop_untrainable_modules=True).
    dropped_modules: tuple[str, ...] = ()


class RiverError(Exception):
    """Base exception for River client errors."""


class _RoutingChunksUnsupported(RiverError):
    """``routing_start`` was refused before sending: the model does not list
    the feature. A rollout engine that chose chunks itself falls back to
    whole-sequence captures on it."""


class AutoCheckpointFailedError(RiverError):
    """A full-weight run's training operation was refused: the run's last
    automatic checkpoint failed, and so did the save the server tried again
    before the operation.

    A full-weight run, SFT or RL, never trains past a missing recovery point.
    The refused operation is the step's first ``forward_backward`` (or a
    bare ``optim_step``), so no gradients are pending. Free space if
    ``message`` says the volume is full (delete a saved checkpoint), then
    submit the operation again, which saves again first. ``Model.step``
    counts a refused optimizer step until ``Model.sync_committed_policy()``
    resynchronizes it.
    """

    #: The error category the server fails the operation with.
    CATEGORY = "auto_checkpoint_failed"

    def __init__(self, message: str):
        # The server's message already names the category.
        super().__init__(message)
        self.message = message


def failed_operation_error(category: str, message: str) -> RiverError:
    """The exception for an operation the server failed with ``category``."""
    if category == AutoCheckpointFailedError.CATEGORY:
        return AutoCheckpointFailedError(message)
    return RiverError(f"{category}: {message}")


class RiverTimeoutError(RiverError):
    """Operation timed out while retaining its recoverable future ID."""

    def __init__(self, message: str, *, request_id: str | None = None):
        super().__init__(message)
        self.request_id = request_id


class CapacityError(RiverError):
    """No capacity available for the operation."""


class AuthenticationError(RiverError):
    """Authentication failed."""


class ModelNotFoundError(RiverError):
    """Model not found."""


class RiverConnectionError(RiverError):
    """Connection or communication error with the River API server.

    This wraps gRPC errors with a more user-friendly message while preserving
    the original error details for debugging.

    Attributes:
        message: Human-readable error message
        status_code: gRPC status code name (e.g., "UNAVAILABLE", "DEADLINE_EXCEEDED")
        details: Additional error details from the server
        original_error: The original gRPC RpcError for debugging
        error_code: Structured server reason, such as IMAGE_EXPIRED
        image_id: Image requiring re-upload, when supplied by the server
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: str | None = None,
        details: str | None = None,
        original_error: Exception | None = None,
    ):
        self.message = message
        self.status_code = status_code
        self.details = details
        self.original_error = original_error
        self.error_code: str | None = None
        self.image_id: str | None = None

        # Build a clean error message
        parts = [message]
        if status_code:
            parts.append(f"[{status_code}]")
        if details:
            parts.append(f"- {details}")

        super().__init__(" ".join(parts))

    @classmethod
    def from_grpc_error(
        cls,
        error: Exception,
        context: str = "API call",
    ) -> RiverConnectionError:
        """Create a RiverConnectionError from a gRPC RpcError."""
        import grpc

        if not isinstance(error, grpc.RpcError):
            return cls(f"{context} failed: {error}", original_error=error)

        code = error.code()  # type: ignore[union-attr]
        details = error.details()  # type: ignore[union-attr]

        code_messages = {
            grpc.StatusCode.UNAVAILABLE: "Server is unavailable. Check your network connection and endpoint.",
            grpc.StatusCode.DEADLINE_EXCEEDED: "Request timed out. The server may be overloaded.",
            grpc.StatusCode.UNAUTHENTICATED: "Authentication failed. Check your API key.",
            grpc.StatusCode.PERMISSION_DENIED: "Permission denied. You may not have access to this resource.",
            grpc.StatusCode.NOT_FOUND: "Resource not found.",
            grpc.StatusCode.ALREADY_EXISTS: "Resource already exists.",
            grpc.StatusCode.RESOURCE_EXHAUSTED: "Server capacity exceeded. Try again later.",
            grpc.StatusCode.FAILED_PRECONDITION: "Operation failed due to invalid state.",
            grpc.StatusCode.ABORTED: "Operation was aborted.",
            grpc.StatusCode.INTERNAL: "Internal server error.",
            grpc.StatusCode.UNKNOWN: "An unknown error occurred.",
            grpc.StatusCode.INVALID_ARGUMENT: "Invalid request parameters.",
            grpc.StatusCode.CANCELLED: "Request was cancelled.",
        }

        base_message = code_messages.get(code, f"{context} failed")
        status_name = code.name if code else "UNKNOWN"

        result = cls(
            base_message,
            status_code=status_name,
            details=details,
            original_error=error,
        )
        metadata = (
            dict(error.trailing_metadata() or ())
            if isinstance(error, (grpc.Call, grpc.aio.AioRpcError))
            else {}
        )
        result.error_code = metadata.get("river-error-code")
        result.image_id = metadata.get("river-image-id")
        return result


class SessionHeartbeatError(RiverConnectionError):
    """Session heartbeat was lost or rejected while a session was active."""

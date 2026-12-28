"""Values of an encrypted Session, as Workflow and activity code hold them. Experimental.

The worker of an encrypted Session runs with the Workflows payload encryption mode ``partial``.
In its code, an ``EncryptedValue`` holds the plain JSON of the value in ``data``: the Workflows
codec encrypts ``data`` when the value leaves the worker in a Temporal payload or an event, and
decrypts it when the worker reads it back. So sealing and opening here need no key.
"""

import base64
import contextvars
import enum
import functools
import inspect
import json
import typing
from collections.abc import Callable, Coroutine, Iterable
from typing import Any

import mistralai.workflows as workflows
import pydantic_core
import temporalio.activity
import temporalio.api.common.v1
import temporalio.workflow
from mistralai.extra.workflows.encoding.config import (
    PayloadEncryptionConfig,
    PayloadEncryptionMode,
    WorkflowEncodingConfig,
    ZstdCompressionConfig,
)
from mistralai.extra.workflows.encoding.models import EncodedPayloadOptions
from mistralai.extra.workflows.encoding.payload_compressor import compressor_from_config
from mistralai.extra.workflows.encoding.payload_encoder import PayloadEncoder
from mistralai.workflows.core.config.config import config as workflows_config
from mistralai.workflows.core.encoding import (
    build_temporal_payload_metadata,
    serialize_encoding_options,
)
from mistralai.workflows.core.temporal.context_handler_interceptor import retrieve_context
from mistralai.workflows.core.temporal.payload_codec import MistralWorkflowsPayloadCodec
from mistralai.workflows.models import PayloadMetadataKeys, WorkflowContext
from pydantic import BaseModel, Field, JsonValue, SecretStr, TypeAdapter
from pydantic_core import to_jsonable_python
from temporalio.converter import PayloadCodec
from temporalio.exceptions import ActivityError, ApplicationError

from ....session_values import EncryptedValue
from ...content_encryption import ENCRYPTED_ERROR_TEXT
from ...errors import ApplicationFailure
from .application_errors import activity_failure, application_error, uncarried
from .sticky_activities import SEALED_FORM_ATTRIBUTE, call_activity

# Partial encryption runs before the codec compresses, so a large value only the worker reads is
# compressed here first: ciphertext does not shrink, and Temporal refuses a payload over 2 MB.
_COMPRESSED_PREFIX = "zstd:"
_COMPRESS_ABOVE_BYTES = 64 * 1024


def seal_compact_for_codec(value: JsonValue) -> EncryptedValue:
    """``value`` sealed as ``seal_for_codec`` does, compressed first when large.

    Only for values this worker reads back, such as continue-as-new state: a client cannot read it.
    """

    return _seal(value)


def open_compact_from_codec(value: EncryptedValue) -> JsonValue:
    """The value that ``seal_compact_for_codec`` sealed, once the codec decrypted it."""

    return json.loads(_expand(value.data))


def _compact(text: str) -> str:
    raw = text.encode()
    if len(raw) < _COMPRESS_ABOVE_BYTES:
        return text
    compressed = compressor_from_config(ZstdCompressionConfig()).compress(raw)
    return _COMPRESSED_PREFIX + base64.b64encode(compressed).decode()


def _expand(text: str) -> str:
    # JSON never starts with the prefix, so an uncompressed value reads as is.
    if not text.startswith(_COMPRESSED_PREFIX):
        return text
    compressed = base64.b64decode(text.removeprefix(_COMPRESSED_PREFIX))
    return compressor_from_config(ZstdCompressionConfig()).decompress(compressed).decode()


_SEALS_ACTIVITY_PAYLOADS = "_harness_seals_activity_payloads"
SEALABLE_ACTIVITY_ATTRIBUTE = "_harness_sealable_activity"
"""Set on both functions a worker registers for a `sealable_activity`; a test lists the others."""
_SEALED_ACTIVITY_ATTRIBUTE = SEALED_FORM_ATTRIBUTE
# Set while a sealable activity runs with sealed payloads, so what it sends Temporal itself, such as
# heartbeat details, is sealed too.
_RUNNING_SEALED = contextvars.ContextVar("harness_activity_payloads_sealed", default=False)
# Set once per worker process, before it starts: a worker with the Session key runs only encrypted
# Sessions.
_PLAIN_PAYLOADS_REFUSED = False


MAX_WORKFLOW_PAYLOAD_BYTES = 2_000_000
_ESTIMATE_ONLY_ENCRYPTION_KEY = SecretStr("0" * 64)


class _PayloadSizeEstimator(typing.Protocol):
    def estimate_encoded_payload_size(
        self,
        data: bytes | str,
        context: WorkflowContext | None = None,
        *,
        allow_offloading: bool = True,
        force_offload: bool = False,
    ) -> tuple[int, list[EncodedPayloadOptions]]: ...


def supports_encoded_payload_size_estimate() -> bool:
    """Whether the installed ``PayloadEncoder`` exposes deterministic encoded-size estimation."""

    return callable(getattr(PayloadEncoder, "estimate_encoded_payload_size", None))


def _payload_wire_size(
    payload: temporalio.api.common.v1.Payload,
    encoded_len: int,
    options: list[EncodedPayloadOptions],
    context: WorkflowContext | None,
) -> int:
    if context is not None:
        metadata = build_temporal_payload_metadata(context, options, False)
    else:
        metadata = dict(payload.metadata)
        if options:
            metadata[PayloadMetadataKeys.ENCODING_OPTIONS] = serialize_encoding_options(options)
            if EncodedPayloadOptions.ENCRYPTED in options:
                metadata[PayloadMetadataKeys.ENCODING_ORIGINAL] = metadata.get(
                    PayloadMetadataKeys.ENCODING, b""
                )
                metadata[PayloadMetadataKeys.ENCODING] = (
                    MistralWorkflowsPayloadCodec.BINARY_ENCRYPTED_ENCODING
                )
    meta_bytes = temporalio.api.common.v1.Payload(metadata=metadata).ByteSize()
    if encoded_len == 0:
        return meta_bytes
    # Protobuf field 2 (`Payload.data`): 1-byte tag + base-128 varint length + bytes.
    return meta_bytes + 1 + (encoded_len.bit_length() + 6) // 7 + encoded_len


def scheduled_argument_bytes(
    *args: object,
    max_bytes: int | None = MAX_WORKFLOW_PAYLOAD_BYTES,
) -> int:
    """The bytes of a sealable activity's arguments, as this Workflow schedules them, at most.

    When ``PayloadEncoder`` exposes ``estimate_encoded_payload_size``, measures the Workflows-
    encoded wire size across compression, encryption, and offloading eligibility. When
    ``max_bytes`` is set, skips estimator-side synchronous compression whenever the uncompressed,
    non-offloaded wire size (raw for unencrypted payloads, or post-encryption for
    encrypted/sealed payloads) already fits within ``max_bytes``; offloading only shrinks the
    wire payload, so admission is unchanged. Pass ``max_bytes=None`` to always compute the full
    estimated encoded size. Otherwise falls back to pre-compression serialized size plus sealed
    ciphertext growth.
    """

    sealed = _seals_activity_payloads()
    values: list[object] = [_seal(value) for value in args] if sealed else list(args)
    payloads = temporalio.workflow.payload_converter().to_payloads(values)
    if not supports_encoded_payload_size_estimate():
        raw_total = sum(payload.ByteSize() for payload in payloads)
        if sealed:
            return raw_total + sum(
                _encrypted_growth(typing.cast(EncryptedValue, value).data) for value in values
            )
        return raw_total

    context = retrieve_context()
    raw_wire_total = sum(
        _payload_wire_size(payload, len(payload.data), [], context) for payload in payloads
    )
    worker = workflows_config.worker
    offloading = worker.temporal_payload_offloading
    encryption = worker.temporal_payload_encryption
    compression = worker.temporal_payload_compression
    valid_offloading = offloading if offloading is not None and offloading.storage_config else None
    valid_encryption = (
        encryption
        if encryption is not None
        and encryption.main_key is not None
        and encryption.main_key.get_secret_value()
        else None
    )
    if sealed and valid_encryption is None:
        # Encrypted Sessions always run under partial encryption; the estimator never uses the key.
        valid_encryption = PayloadEncryptionConfig(
            mode=PayloadEncryptionMode.PARTIAL,
            main_key=_ESTIMATE_ONLY_ENCRYPTION_KEY,
        )
    if valid_offloading is None and valid_encryption is None and compression is None:
        return raw_wire_total

    if max_bytes is not None and valid_encryption is None and raw_wire_total <= max_bytes:
        return raw_wire_total

    if max_bytes is not None and valid_encryption is not None and compression is not None:
        uncompressed_estimator = typing.cast(
            _PayloadSizeEstimator,
            PayloadEncoder(
                encoding_config=WorkflowEncodingConfig(
                    payload_offloading=None,
                    payload_encryption=valid_encryption,
                    payload_compression=None,
                )
            ),
        )
        uncompressed_wire_total = sum(
            _payload_wire_size(
                payload,
                *uncompressed_estimator.estimate_encoded_payload_size(
                    payload.data, context, allow_offloading=False
                ),
                context,
            )
            for payload in payloads
        )
        if uncompressed_wire_total <= max_bytes:
            return uncompressed_wire_total

    estimator = typing.cast(
        _PayloadSizeEstimator,
        PayloadEncoder(
            encoding_config=WorkflowEncodingConfig(
                payload_offloading=valid_offloading,
                payload_encryption=valid_encryption,
                payload_compression=compression,
            )
        ),
    )
    return sum(
        _payload_wire_size(
            payload, *estimator.estimate_encoded_payload_size(payload.data, context), context
        )
        for payload in payloads
    )


# The Workflows codec encrypts with AES-GCM: a 12-byte nonce before the ciphertext, a 16-byte tag
# after it.
_NONCE_AND_TAG_BYTES = 12 + 16


def _encrypted_growth(text: str) -> int:
    # The payload holds the text as a JSON string, at least as long as its bytes, so the growth
    # is never counted short.
    size = len(text.encode())
    return 4 * -(-(size + _NONCE_AND_TAG_BYTES) // 3) - size


class PayloadOffloaded(enum.Enum):
    """The codec sends the payload to blob storage: Temporal receives a small reference to it."""

    OFFLOADED = "offloaded"


async def sealable_result_bytes(result: object) -> int | PayloadOffloaded:
    """The bytes the running sealable activity's ``result`` takes as its worker's codec sends it.

    In an encrypted Session the activity returns its result sealed; the worker sends the
    result's JSON, which the codec encodes. Offloaded when the codec sends the result to blob
    storage, from its offloading size: Temporal then receives a small reference, so no payload
    size limits the result. Outside an activity, or with no Workflows codec, the bytes of the
    result's JSON.
    """

    data = pydantic_core.to_json(_seal(result) if activity_payloads_sealed() else result)
    codec = _running_activity_codec()
    if not isinstance(codec, MistralWorkflowsPayloadCodec):
        return len(data)
    encoder = codec.payload_encoder
    encoded, options = await encoder.encode_payload_content(data, allow_offloading=False)
    # The codec decides to offload before it encrypts the whole payload.
    offloadable = len(encoded) - (
        _NONCE_AND_TAG_BYTES if EncodedPayloadOptions.ENCRYPTED in options else 0
    )
    offloading = encoder.offloading_config
    if offloading is not None and offloadable >= offloading.min_size_bytes:
        return PayloadOffloaded.OFFLOADED
    return len(encoded)


def _running_activity_codec() -> PayloadCodec | None:
    if not temporalio.activity.in_activity():
        return None
    return temporalio.activity.client().data_converter.payload_codec


def activity_payloads_sealed() -> bool:
    """Whether the running activity got sealed payloads, so it seals what else it sends Temporal."""

    return _RUNNING_SEALED.get()


def session_content_sealed() -> bool:
    """Whether the running Workflow or activity belongs to an encrypted Session."""

    return activity_payloads_sealed() or _seals_activity_payloads()


def refuse_plain_activity_payloads() -> None:
    """Refuse the plain form of every sealable activity: this process runs only encrypted Sessions.

    The refusal happens when an activity runs, never in Workflow code, so a recorded plain history
    still replays.
    """

    global _PLAIN_PAYLOADS_REFUSED
    _PLAIN_PAYLOADS_REFUSED = True


def seal_activity_payloads() -> None:
    """From now on, seal the payloads of every sealable activity this Workflow calls.

    For the Workflow of an encrypted Session: Temporal history then holds its activity arguments,
    results and failure texts only encrypted.
    """

    setattr(temporalio.workflow.instance(), _SEALS_ACTIVITY_PAYLOADS, True)


def sealable_activity[**P, R](
    *,
    sealed_cancellation_type: temporalio.workflow.ActivityCancellationType = (
        temporalio.workflow.ActivityCancellationType.TRY_CANCEL
    ),
    **activity_options: Any,
) -> Callable[[Callable[P, Coroutine[Any, Any, R]]], Callable[P, Coroutine[Any, Any, R]]]:
    """``workflows.activity(**activity_options)``, whose payloads an encrypted Session seals.

    In a Workflow that called ``seal_activity_payloads``, the call goes to a second activity, named
    after the first with ``_sealed``. Each argument and the result travel as an
    ``EncryptedValue`` that holds their JSON, and a failure's text and details travel sealed
    under a fixed text. The activity opens them back to their declared types, and the Workflow gets
    the result and the failure as the activity produced them. Other Workflows call the first
    activity, unchanged.

    ``sealed_cancellation_type`` applies to the second activity only: the Agents API cannot read
    what it published sealed, so only the activity can complete it when the Workflow cancels it.
    A sticky activity scheduled with a pickup bound (``sticky_activities.call_activity``) does not
    take it.
    """

    def decorate(
        function: Callable[P, Coroutine[Any, Any, R]],
    ) -> Callable[P, Coroutine[Any, Any, R]]:
        hints = typing.get_type_hints(function)
        signature = inspect.signature(function)
        # Built once per activity: building a TypeAdapter is the costly part of opening a value.
        param_adapters = {name: TypeAdapter[object](hints[name]) for name in signature.parameters}
        return_adapter = TypeAdapter[object](hints["return"])
        plain_name = activity_options.get("name") or function.__name__

        async def run_sealed(*args: EncryptedValue) -> EncryptedValue:
            bound = signature.bind(*args)
            token = _RUNNING_SEALED.set(True)
            try:
                # Opened inside the try: a validation error quotes the value it refused.
                for name, value in bound.arguments.items():
                    bound.arguments[name] = _open(value, param_adapters[name])
                result = await function(*bound.args, **bound.kwargs)
                return _seal(result)
            except Exception as error:
                # Mapped first, so the sealed failure keeps an ApplicationFailure's retry flag.
                mapped = (
                    application_error(error) if isinstance(error, ApplicationFailure) else error
                )
                raise _sealed_failure(mapped) from None
            finally:
                _RUNNING_SEALED.reset(token)

        run_sealed.__qualname__ = function.__qualname__
        run_sealed.__module__ = function.__module__
        # Temporal decodes every argument and the result as a sealed value.
        run_sealed.__annotations__ = {
            **dict.fromkeys(param_adapters, EncryptedValue),
            "return": EncryptedValue,
        }
        run_sealed.__signature__ = signature.replace(  # pyright: ignore[reportFunctionMemberAccess]
            parameters=[
                parameter.replace(annotation=EncryptedValue)
                for parameter in signature.parameters.values()
            ],
            return_annotation=EncryptedValue,
        )

        @functools.wraps(function)
        async def run_plain(*args: P.args, **kwargs: P.kwargs) -> R:
            # Awaited in-process inside the sealed form of another sealable activity, it runs as
            # part of that sealed call: its arguments and result never reach Temporal on their own.
            if _PLAIN_PAYLOADS_REFUSED and not _RUNNING_SEALED.get():
                raise ApplicationError(
                    "This worker runs only encrypted Sessions", non_retryable=True
                )
            try:
                return await function(*args, **kwargs)
            except ApplicationFailure as failure:
                # Called in-process, a failure a retry cannot fix is carried past the local retry,
                # whichever code raised it.
                if (raised := activity_failure(failure)) is None:
                    raise
                raise raised  # noqa: B904 - it carries the failure's own cause

        setattr(run_plain, SEALABLE_ACTIVITY_ATTRIBUTE, True)
        setattr(run_sealed, SEALABLE_ACTIVITY_ATTRIBUTE, True)
        # The plain form keeps TRY_CANCEL: the Agents API completes plain entries from the
        # patches it relayed.
        plain = workflows.activity(**activity_options)(run_plain)
        sealed = workflows.activity(
            **{**activity_options, "name": _sealed_activity_name(plain_name)},
            cancellation_type=sealed_cancellation_type,
        )(run_sealed)

        @functools.wraps(plain)
        async def call(*args: P.args, **kwargs: P.kwargs) -> R:
            if not _seals_activity_payloads():
                return await uncarried(call_activity(plain, *args, **kwargs))
            bound = signature.bind(*args, **kwargs)
            # By position, so a default skipped by keyword keeps its place.
            bound.apply_defaults()
            sealed_args = [_seal(value) for value in bound.arguments.values()]
            try:
                result = await call_activity(sealed, *sealed_args)
            except ActivityError as error:
                # Its cause is the opened failure, which Workflow code reads.
                raise _opened_failure(error)  # noqa: B904
            return typing.cast(R, _open_in_workflow(result, return_adapter))

        setattr(call, _SEALED_ACTIVITY_ATTRIBUTE, sealed)
        return call

    return decorate


def with_sealed_activities(activities: Iterable[Callable[..., Any]]) -> list[Callable[..., Any]]:
    """``activities``, each ``sealable_activity`` followed by its sealed activity.

    For a worker that lists its activities instead of taking every registered one, as
    ``workflows.run_worker`` does: without the sealed activity, an encrypted Session's call fails.
    """

    # Typed as Temporal's `Worker(activities=...)` takes them.
    listed: list[Callable[..., Any]] = []
    for activity in activities:
        listed.append(activity)
        sealed = getattr(activity, _SEALED_ACTIVITY_ATTRIBUTE, None)
        if sealed is not None:
            listed.append(sealed)
    return listed


def is_running_activity(name: str) -> bool:
    """Whether the running activity is the sealable activity ``name``, plain or sealed."""

    return temporalio.activity.in_activity() and temporalio.activity.info().activity_type in {
        name,
        _sealed_activity_name(name),
    }


def _sealed_activity_name(name: str) -> str:
    return f"{name}_sealed"


def _seals_activity_payloads() -> bool:
    return temporalio.workflow.in_workflow() and getattr(
        temporalio.workflow.instance(), _SEALS_ACTIVITY_PAYLOADS, False
    )


def _seal(value: object) -> EncryptedValue:
    # As the plain converter writes it, so a sealed value opens to what a plain one decodes to.
    data = pydantic_core.to_json(value).decode()
    return EncryptedValue(data=_compact(data))


def _open(value: EncryptedValue, adapter: TypeAdapter[object]) -> object:
    return adapter.validate_json(_expand(value.data))


def _open_in_workflow(value: EncryptedValue, adapter: TypeAdapter[object]) -> object:
    try:
        return _open(value, adapter)
    except Exception:
        # The Session host passes a NondeterminismError back to Temporal, which fails only the
        # Workflow task, as a plain result that does not decode does. A Harness path that catches
        # every error (hooks, MCP, connectors, filesystem writes) records it as a failure under the
        # fixed text instead. History records the task's text in clear, and a validation error
        # quotes the value.
        raise temporalio.workflow.NondeterminismError(ENCRYPTED_ERROR_TEXT) from None


class _SealedFailure(BaseModel):
    message: str
    details: list[JsonValue] = Field(default_factory=list)


_SEALED_FAILURE_ADAPTER = TypeAdapter[object](_SealedFailure)


def _sealed_failure(error: Exception) -> ApplicationError:
    """``error`` under the fixed text, its text and details sealed, its retry hints kept."""

    try:
        if isinstance(error, ApplicationError):
            # In their JSON form, as Workflow code reads the details of a plain failure.
            details = to_jsonable_python(list(error.details), fallback=str)
            failure = _SealedFailure(message=error.message, details=details)
        else:
            failure = _SealedFailure(message=str(error))
        sealed = _seal(failure).model_dump()
    except Exception:
        # Text that does not serialize (bytes that are not UTF-8, a lone surrogate, a failing
        # __str__). Without this, the failure would lose its type and retry hints.
        sealed = _seal(_SealedFailure(message=ENCRYPTED_ERROR_TEXT)).model_dump()
    if not isinstance(error, ApplicationError):
        return ApplicationError(ENCRYPTED_ERROR_TEXT, sealed, type=type(error).__name__)
    return ApplicationError(
        ENCRYPTED_ERROR_TEXT,
        sealed,
        type=error.type,
        non_retryable=error.non_retryable,
        next_retry_delay=error.next_retry_delay,
        category=error.category,
    )


# The opened error must never escape a handler: a Temporal failure built from it would record the
# real text in history.
def _opened_failure(error: ActivityError) -> ActivityError:
    """``error`` with its sealed failure opened, as Workflow code reads a raised one."""

    cause = error.cause
    if (
        not isinstance(cause, ApplicationError)
        or cause.message != ENCRYPTED_ERROR_TEXT
        or not cause.details
    ):
        return error
    try:
        sealed = EncryptedValue.model_validate(cause.details[0])
    except ValueError:
        return error
    failure = typing.cast(_SealedFailure, _open_in_workflow(sealed, _SEALED_FAILURE_ADAPTER))
    opened = ActivityError(
        error.message,
        scheduled_event_id=error.scheduled_event_id,
        started_event_id=error.started_event_id,
        identity=error.identity,
        activity_type=error.activity_type,
        activity_id=error.activity_id,
        retry_state=error.retry_state,
    )
    opened.__cause__ = ApplicationError(
        failure.message,
        *failure.details,
        type=cause.type,
        non_retryable=cause.non_retryable,
        next_retry_delay=cause.next_retry_delay,
        category=cause.category,
    )
    return opened


__all__ = [
    "activity_payloads_sealed",
    "is_running_activity",
    "refuse_plain_activity_payloads",
    "seal_activity_payloads",
    "session_content_sealed",
    "sealable_activity",
    "with_sealed_activities",
    "open_compact_from_codec",
    "seal_compact_for_codec",
]

"""Runtime search key ingestion for RFC-402 (V3).

Keys arrive at runtime, so unlike the V1 input path there is no startup validation to lean
on. Failures split three ways by whether a later attempt could succeed:

- Transient (5xx, 429, 408, no response): retried, then logged at warning and dropped.
- Permanent (any other status, unparseable body): logged at error and dropped. A server
  deploy can produce these fleet-wide mid-run, so they must not fail healthy executions;
  the error log is the alerting signal.
- Bugs (any other in-process exception): non-retryable, and they fail the execution. Only
  an SDK or caller change causes one, so it surfaces on the first run, not in production.

A local activity surfaces application failures bare, but timeouts and cancellation wrapped
in ActivityError, so the caller has to unwrap before classifying.

The strict upsert and delete (subscriptions) raise a `SEARCH_KEYS_NOT_PERSISTED`
ApplicationError wherever the default ones log and drop, including a partially persisted upsert. It is
non-retryable, except for exhausted transient failures inside an activity, which the
activity's own retry policy may still recover.

Both operations name the execution by its Temporal run id. The legacy execution token hash
is no longer sent: it never applied to deletes, and a server predating the run-id path
rejects the request, which the permanent-failure branch already degrades.

Values are stored UNENCRYPTED.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, Awaitable, Callable, Mapping, Sequence
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from datetime import timedelta
from itertools import islice
from typing import Any, NoReturn, TypeVar

import httpx
import temporalio.activity
import temporalio.common
import temporalio.exceptions
import temporalio.workflow
import tenacity

from mistralai.workflows.core._logger import get_logger
from mistralai.workflows.core._registration.null_value_compat import call_stripping_nulls_on_rejection
from mistralai.workflows.core._registration.search_keys import (
    _RESERVED_KEY_PREFIX,
    SearchKeyBuilder,
    SearchKeyValue,
    _cap_value,
    _coerce_leaf,
    _repr_key,
)
from mistralai.workflows.core.activity import activity
from mistralai.workflows.core.auth.header_files import get_deployment_headers
from mistralai.workflows.core.config.config import (
    INTERNAL_ACTIVITY_PREFIX,
    MAX_SEARCH_KEY_CHARS,
    MAX_SEARCH_KEYS,
)
from mistralai.workflows.core.logging import extract_error_context
from mistralai.workflows.core.temporal.context_handler_interceptor import retrieve_context
from mistralai.workflows.core.worker_client import borrow_worker_client, get_worker_client
from mistralai.workflows.worker_client.errors.no_response_error import NoResponseError
from mistralai.workflows.worker_client.errors.responsevalidationerror import ResponseValidationError
from mistralai.workflows.worker_client.errors.sdkerror import SDKError
from mistralai.workflows.worker_client.sdk import PrivateWorkerClient

logger = get_logger(__name__)

UPSERT_SEARCH_KEYS_ACTIVITY_NAME = f"{INTERNAL_ACTIVITY_PREFIX}upsert_search_keys"
DELETE_SEARCH_KEYS_ACTIVITY_NAME = f"{INTERNAL_ACTIVITY_PREFIX}delete_search_keys"
UPSERT_SEARCH_KEYS_STRICT_ACTIVITY_NAME = f"{INTERNAL_ACTIVITY_PREFIX}upsert_search_keys_strict"
DELETE_SEARCH_KEYS_STRICT_ACTIVITY_NAME = f"{INTERNAL_ACTIVITY_PREFIX}delete_search_keys_strict"

SEARCH_KEYS_NOT_PERSISTED = "SearchKeysNotPersisted"

# None-valued keys upsert where pre-WFL-2404 histories dispatched nothing; the patch keeps replay deterministic.
_UPSERT_NONE_SEARCH_KEYS = "upsert-none-valued-search-keys"

_Payload = TypeVar("_Payload", dict[str, str | None], list[str])

_CONTAINER_TYPES = (Mapping, list, tuple, set, frozenset)

# Retryable alongside 5xx; every other status the server answers with is permanent.
_RETRYABLE_STATUS_CODES = frozenset({408, 429})

# One budget for both dispatch branches and both operations, so they retry alike.
_MAX_REQUEST_ATTEMPTS = 3
_RETRY_BACKOFF_SECONDS = 0.2
_REQUEST_TIMEOUT_SECONDS = 10.0
_REQUEST_TIMEOUT_MS = int(_REQUEST_TIMEOUT_SECONDS * 1000)


def _raise_invalid(message: str) -> NoReturn:
    raise temporalio.exceptions.ApplicationError(message, non_retryable=True)


def _collect_key_errors(key: object, allow_reserved: bool) -> list[str]:
    """Errors for a key the caller must fix."""
    if not isinstance(key, str):
        return [f"Search key must be a string, got {type(key).__name__}."]
    errors: list[str] = []
    if not key or key != key.strip():
        errors.append(f"{_repr_key(key)} must not be empty or padded with whitespace.")
    if ":" in key:
        errors.append(f"{_repr_key(key)} must not contain ':'.")
    if key.endswith("="):
        errors.append(f"{_repr_key(key)} must not end with '='.")
    if not allow_reserved and key.startswith(_RESERVED_KEY_PREFIX):
        errors.append(f"{_repr_key(key)} must not start with `{_RESERVED_KEY_PREFIX}`, which the SDK reserves")
    if len(key) > MAX_SEARCH_KEY_CHARS:
        errors.append(f"{_repr_key(key)} must be at most {MAX_SEARCH_KEY_CHARS} characters")
    return errors


def _raise_collected(errors: list[str]) -> NoReturn:
    raise temporalio.exceptions.ApplicationError("\n".join(errors), non_retryable=True)


def _validate_and_coerce(
    search_keys: Mapping[str, SearchKeyValue], allow_reserved: bool = False
) -> dict[str, str | None]:
    if not isinstance(search_keys, Mapping):
        _raise_invalid(f"add_search_keys expects a mapping, got {type(search_keys).__name__}.")
    if len(search_keys) > MAX_SEARCH_KEYS:
        _raise_invalid(f"add_search_keys accepts at most {MAX_SEARCH_KEYS} keys per call, got {len(search_keys)}.")

    errors: list[str] = []
    coerced: dict[str, str | None] = {}
    for key, value in search_keys.items():
        key_errors = _collect_key_errors(key, allow_reserved)
        errors.extend(key_errors)
        if isinstance(value, _CONTAINER_TYPES):
            errors.append(f"{_repr_key(key)} must map to a scalar value, got {type(value).__name__}.")
            continue
        if not key_errors:
            coerced[key] = None if value is None else _cap_value(key, _coerce_leaf(value))
    if errors:
        _raise_collected(errors)
    return coerced


def _validate_keys(keys: Sequence[str], allow_reserved: bool = False) -> list[str]:
    # A bare string is a Sequence, so without this guard it would delete one key per character.
    if isinstance(keys, (str, bytes)) or not isinstance(keys, Sequence):
        _raise_invalid(f"delete_search_keys expects a list or tuple of keys, got {type(keys).__name__}.")
    if len(keys) > MAX_SEARCH_KEYS:
        _raise_invalid(f"delete_search_keys accepts at most {MAX_SEARCH_KEYS} keys per call, got {len(keys)}.")

    errors: list[str] = []
    validated: dict[str, None] = {}
    for key in islice(keys, MAX_SEARCH_KEYS):
        key_errors = _collect_key_errors(key, allow_reserved)
        errors.extend(key_errors)
        if not key_errors:
            validated[key] = None
    if errors:
        _raise_collected(errors)
    return list(validated)


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, NoResponseError):
        return True
    return isinstance(exc, SDKError) and (exc.status_code >= 500 or exc.status_code in _RETRYABLE_STATUS_CODES)


def _must_propagate(exc: BaseException) -> bool:
    inner = exc.cause if isinstance(exc, temporalio.exceptions.ActivityError) else exc
    if isinstance(inner, temporalio.exceptions.CancelledError):
        return True
    return isinstance(inner, temporalio.exceptions.ApplicationError) and inner.non_retryable


def _bug(exc: Exception, operation: str) -> temporalio.exceptions.ApplicationError:
    return temporalio.exceptions.ApplicationError(
        f"{operation} hit an unexpected {type(exc).__name__}: {exc}",
        type=type(exc).__name__,
        non_retryable=True,
    )


def _not_persisted(message: str, non_retryable: bool = True) -> temporalio.exceptions.ApplicationError:
    return temporalio.exceptions.ApplicationError(message, type=SEARCH_KEYS_NOT_PERSISTED, non_retryable=non_retryable)


def _current_run_id() -> str | None:
    if temporalio.workflow.in_workflow():
        return temporalio.workflow.info().run_id
    if temporalio.activity.in_activity():
        return temporalio.activity.info().workflow_run_id
    return None


@asynccontextmanager
async def _degrade_on_failure(operation: str, temporal_workflow_id: str, strict: bool) -> AsyncGenerator[None, None]:
    try:
        yield
    except ResponseValidationError as exc:
        if strict:
            raise _not_persisted(f"{operation} response could not be parsed: {exc}") from exc
        logger.error(
            "Search key response could not be parsed; skipping",
            operation=operation,
            temporal_workflow_id=temporal_workflow_id,
            **extract_error_context(exc),
        )
    except SDKError as exc:
        if _is_retryable(exc):
            raise
        if strict:
            raise _not_persisted(f"{operation} rejected with status {exc.status_code}: {exc}") from exc
        logger.error(
            "Search key request rejected; skipping",
            operation=operation,
            temporal_workflow_id=temporal_workflow_id,
            status_code=exc.status_code,
        )
    except httpx.TransportError as exc:
        raise NoResponseError(f"{operation} transport failure: {exc}") from exc
    except Exception as exc:
        if _is_retryable(exc):
            raise
        raise _bug(exc, operation) from exc


async def _upsert_search_keys_impl(
    client: PrivateWorkerClient,
    temporal_workflow_id: str,
    temporal_run_id: str,
    search_key_metadata: dict[str, str | None],
    strict: bool = False,
) -> None:
    response = None
    async with _degrade_on_failure("add_search_keys", temporal_workflow_id, strict):
        response = await call_stripping_nulls_on_rejection(
            lambda metadata: client.upsert_execution_metadata_async(
                temporal_workflow_id=temporal_workflow_id,
                temporal_run_id=temporal_run_id,
                search_key_metadata=metadata,
                timeout_ms=_REQUEST_TIMEOUT_MS,
            ),
            search_key_metadata,
        )
    if response is None or response.metadata_status == "ok":
        return
    if strict:
        raise _not_persisted(
            f"Search keys only partially persisted: dropped={response.dropped_keys} truncated={response.truncated_keys}"
        )
    logger.warning(
        "Search keys only partially persisted",
        temporal_workflow_id=temporal_workflow_id,
        dropped_keys=response.dropped_keys,
        truncated_keys=response.truncated_keys,
    )


async def _delete_search_keys_impl(
    client: PrivateWorkerClient,
    temporal_workflow_id: str,
    temporal_run_id: str,
    keys: list[str],
    strict: bool = False,
) -> None:
    async with _degrade_on_failure("delete_search_keys", temporal_workflow_id, strict):
        await client.delete_execution_metadata_async(
            temporal_workflow_id=temporal_workflow_id,
            temporal_run_id=temporal_run_id,
            keys=keys,
            timeout_ms=_REQUEST_TIMEOUT_MS,
        )


def _search_key_client() -> AbstractAsyncContextManager[PrivateWorkerClient]:
    return borrow_worker_client(
        lambda: get_worker_client(headers=get_deployment_headers(), timeout=_REQUEST_TIMEOUT_SECONDS)
    )


# Neither Temporal's RetryPolicy nor @activity's tenacity covers this branch (activity.py).
_retry_transient = tenacity.retry(
    retry=tenacity.retry_if_exception(_is_retryable),
    stop=tenacity.stop_after_attempt(_MAX_REQUEST_ATTEMPTS),
    wait=tenacity.wait_exponential(multiplier=_RETRY_BACKOFF_SECONDS),
    reraise=True,
)
_upsert_with_retries = _retry_transient(_upsert_search_keys_impl)
_delete_with_retries = _retry_transient(_delete_search_keys_impl)


async def _run_request_activity(
    impl: Callable[[PrivateWorkerClient, str, str, _Payload, bool], Awaitable[None]],
    temporal_workflow_id: str,
    temporal_run_id: str,
    payload: _Payload,
    strict: bool,
) -> None:
    async with _search_key_client() as client:
        try:
            await impl(client, temporal_workflow_id, temporal_run_id, payload, strict)
        except (SDKError, NoResponseError) as exc:
            raise temporalio.exceptions.ApplicationError(
                f"http_status={getattr(exc, 'status_code', None)} body={getattr(exc, 'body', None)}: {exc}",
                type=type(exc).__name__,
            ) from exc


@activity(name=UPSERT_SEARCH_KEYS_ACTIVITY_NAME, _allow_reserved_name=True)
async def _upsert_search_keys(
    temporal_workflow_id: str,
    temporal_run_id: str,
    search_key_metadata: dict[str, str | None],
) -> None:
    await _run_request_activity(
        _upsert_search_keys_impl, temporal_workflow_id, temporal_run_id, search_key_metadata, strict=False
    )


@activity(name=DELETE_SEARCH_KEYS_ACTIVITY_NAME, _allow_reserved_name=True)
async def _delete_search_keys(temporal_workflow_id: str, temporal_run_id: str, keys: list[str]) -> None:
    await _run_request_activity(_delete_search_keys_impl, temporal_workflow_id, temporal_run_id, keys, strict=False)


@activity(name=UPSERT_SEARCH_KEYS_STRICT_ACTIVITY_NAME, _allow_reserved_name=True)
async def _upsert_search_keys_strict(
    temporal_workflow_id: str,
    temporal_run_id: str,
    search_key_metadata: dict[str, str | None],
) -> None:
    await _run_request_activity(
        _upsert_search_keys_impl, temporal_workflow_id, temporal_run_id, search_key_metadata, strict=True
    )


@activity(name=DELETE_SEARCH_KEYS_STRICT_ACTIVITY_NAME, _allow_reserved_name=True)
async def _delete_search_keys_strict(temporal_workflow_id: str, temporal_run_id: str, keys: list[str]) -> None:
    await _run_request_activity(_delete_search_keys_impl, temporal_workflow_id, temporal_run_id, keys, strict=True)


async def _dispatch(
    activity_fn: Callable[[str, str, _Payload], Awaitable[None]],
    direct_fn: Callable[[PrivateWorkerClient, str, str, _Payload, bool], Awaitable[None]],
    payload: _Payload,
    failure_message: str,
    strict: bool = False,
) -> None:
    """Run one search key request against the current execution, degrading on failure unless strict."""
    ctx = retrieve_context()
    run_id = _current_run_id()
    if ctx is None or run_id is None:
        if strict:
            raise _not_persisted(f"{failure_message}: no execution run id available")
        logger.warning(
            "No execution run id available; skipping search key request",
            failure_message=failure_message,
            search_keys=sorted(payload),
        )
        return

    try:
        if temporalio.workflow.in_workflow():
            await temporalio.workflow.execute_local_activity(
                activity_fn,
                args=[ctx.execution_id, run_id, payload],
                start_to_close_timeout=timedelta(seconds=_REQUEST_TIMEOUT_SECONDS),
                retry_policy=temporalio.common.RetryPolicy(
                    initial_interval=timedelta(seconds=_RETRY_BACKOFF_SECONDS),
                    backoff_coefficient=2.0,
                    maximum_attempts=_MAX_REQUEST_ATTEMPTS,
                ),
            )
        else:
            async with _search_key_client() as client:
                await direct_fn(client, ctx.execution_id, run_id, payload, strict)
    except (
        SDKError,
        NoResponseError,
        temporalio.exceptions.ActivityError,
        temporalio.exceptions.ApplicationError,
    ) as exc:
        # Bugs, cancellation and strict permanent failures reach the caller as they are.
        if _must_propagate(exc):
            raise
        if strict:
            detail = exc.cause if isinstance(exc, temporalio.exceptions.ActivityError) and exc.cause else exc
            raise _not_persisted(
                f"{failure_message}: {detail}", non_retryable=temporalio.workflow.in_workflow()
            ) from exc
        logger.warning(failure_message, search_keys=sorted(payload), **extract_error_context(exc))


async def ingest_search_keys(search_keys: Mapping[str, SearchKeyValue], _allow_reserved: bool = False) -> None:
    coerced = _validate_and_coerce(search_keys, allow_reserved=_allow_reserved)
    if coerced and temporalio.workflow.in_workflow() and all(value is None for value in coerced.values()):
        if not temporalio.workflow.patched(_UPSERT_NONE_SEARCH_KEYS):
            coerced = {}
    if coerced:
        await _dispatch(_upsert_search_keys, _upsert_with_retries, coerced, "Failed to upsert search keys")


async def discard_search_keys(keys: Sequence[str], _allow_reserved: bool = False) -> None:
    validated = _validate_keys(keys, allow_reserved=_allow_reserved)
    if validated:
        await _dispatch(_delete_search_keys, _delete_with_retries, validated, "Failed to delete search keys")


async def ingest_search_keys_strict(search_keys: Mapping[str, SearchKeyValue]) -> None:
    """Upsert search keys, raising a `SEARCH_KEYS_NOT_PERSISTED` error unless all are persisted."""
    coerced = _validate_and_coerce(search_keys)
    if coerced:
        await _dispatch(
            _upsert_search_keys_strict,
            _upsert_with_retries,
            coerced,
            "Failed to upsert search keys",
            strict=True,
        )


async def discard_search_keys_strict(keys: Sequence[str]) -> None:
    """Delete search keys, raising a `SEARCH_KEYS_NOT_PERSISTED` error unless the delete succeeded."""
    validated = _validate_keys(keys, allow_reserved=False)
    if validated:
        await _dispatch(
            _delete_search_keys_strict,
            _delete_with_retries,
            validated,
            "Failed to delete search keys",
            strict=True,
        )


def _builder_name(builder: SearchKeyBuilder) -> str:
    return getattr(builder, "__qualname__", None) or repr(builder)


async def save_built_search_keys(
    builders: Sequence[SearchKeyBuilder], entrypoint_input: Any, dot_path_keys: Sequence[str]
) -> None:
    """Strictly persist the keys built from the entrypoint input; a failing builder fails the execution."""
    owners: dict[str, str] = dict.fromkeys(dot_path_keys, "a dot path")
    built: dict[str, SearchKeyValue] = {}
    for builder in builders:
        name = _builder_name(builder)
        try:
            keys = dict(builder(entrypoint_input))
        except Exception as exc:
            raise temporalio.exceptions.ApplicationError(
                f"Search key builder `{name}` failed: {exc}",
                type=type(exc).__name__,
                non_retryable=True,
            ) from exc
        collisions = [key for key in keys if key in owners]
        if collisions:
            _raise_collected(
                [f"{_repr_key(key)} from builder `{name}` is already set by {owners[key]}." for key in collisions]
            )
        owners.update(dict.fromkeys(keys, f"builder `{name}`"))
        built.update(keys)
    if len(owners) > MAX_SEARCH_KEYS:
        _raise_invalid(
            f"search_keys may set at most {MAX_SEARCH_KEYS} keys, got {len(dot_path_keys)} from dot paths "
            f"and {len(built)} from builders."
        )
    await ingest_search_keys_strict(built)

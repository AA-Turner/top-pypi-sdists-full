"""Session-scoped background processes owned by an authenticated local server.

The public functions derive stable process and operation identities from Core
Action and call identities. ``process_wait`` and ``process_dispose`` are host
lifecycle operations rather than model-facing tools.
"""

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, cast

from .client import ProcessClient, ProcessServerError
from .protocol import (
    DEFAULT_OUTPUT_PAGE_BYTES,
    DEFAULT_PROCESS_OWNER,
    PROTOCOL_VERSION,
    BackgroundProcessOperation,
    JsonObject,
    JsonValue,
    ProcessCommandEnvironment,
    ProcessEnvBase,
    ProcessOwner,
    ProcessProtocolError,
    ProcessStdio,
    failure,
    operation_id_for,
    process_id_belongs_to,
    process_id_for,
    success,
)
from .store import ProcessStore

type _ProcessOperationHandler = Callable[..., JsonObject]


def process_start(
    *,
    session_id: str,
    action_id: str,
    call_id: str,
    command: str,
    command_environment: ProcessCommandEnvironment,
    cwd: str = "",
    env: dict[str, str] | None = None,
    base_env: Mapping[str, str] | None = None,
    env_base: ProcessEnvBase = "inherit",
    owner: ProcessOwner = DEFAULT_PROCESS_OWNER,
    stdio: ProcessStdio = "terminal",
    limit: int,
    state_root: str | Path | None = None,
    bundle_digest: str | None = None,
    idle_timeout_seconds: float | None = None,
    exit_with_parent: bool = False,
) -> JsonObject:
    process_id = process_id_for(session_id, action_id, call_id)
    operation_id = operation_id_for("start", session_id, action_id, call_id)
    payload: JsonObject = {
        "operationId": operation_id,
        "processId": process_id,
        "command": command,
        "commandEnvironment": command_environment,
        "cwd": cwd,
        "env": cast(JsonObject, env or {}),
        "envBase": env_base,
        "owner": owner,
        "stdio": stdio,
    }
    if base_env is not None:
        payload["baseEnv"] = cast(JsonObject, dict(base_env))
    return _open_client(
        session_id, state_root, bundle_digest, limit, idle_timeout_seconds, exit_with_parent
    ).request(
        "process_start",
        payload,
    )


def process_output(
    *,
    session_id: str,
    process_id: str,
    from_: str = "start",
    cursor: int = 0,
    wait_ms: int = 0,
    max_bytes: int = DEFAULT_OUTPUT_PAGE_BYTES,
    owner: ProcessOwner = DEFAULT_PROCESS_OWNER,
    limit: int,
    state_root: str | Path | None = None,
    bundle_digest: str | None = None,
    idle_timeout_seconds: float | None = None,
    exit_with_parent: bool = False,
) -> JsonObject:
    return _open_client(
        session_id, state_root, bundle_digest, limit, idle_timeout_seconds, exit_with_parent
    ).request(
        "process_output",
        {
            "processId": process_id,
            "from": from_,
            "cursor": cursor,
            "waitMs": wait_ms,
            "maxBytes": max_bytes,
            "owner": owner,
        },
    )


def process_write(
    *,
    session_id: str,
    action_id: str,
    call_id: str,
    process_id: str,
    text: str | None = None,
    control: list[str] | None = None,
    bytes_base64: str | None = None,
    owner: ProcessOwner = DEFAULT_PROCESS_OWNER,
    limit: int,
    state_root: str | Path | None = None,
    bundle_digest: str | None = None,
    idle_timeout_seconds: float | None = None,
    exit_with_parent: bool = False,
) -> JsonObject:
    payload: JsonObject = {
        "operationId": operation_id_for("write", session_id, action_id, call_id),
        "processId": process_id,
        "owner": owner,
    }
    if text is not None:
        payload["text"] = text
    if control is not None:
        payload["control"] = cast(list[JsonValue], control)
    if bytes_base64 is not None:
        payload["bytesBase64"] = bytes_base64
    return _open_client(
        session_id, state_root, bundle_digest, limit, idle_timeout_seconds, exit_with_parent
    ).request("process_write", payload)


def process_list(
    *,
    session_id: str,
    start_intent_process_ids: list[str] | None = None,
    owner: ProcessOwner = DEFAULT_PROCESS_OWNER,
    limit: int,
    state_root: str | Path | None = None,
    bundle_digest: str | None = None,
    idle_timeout_seconds: float | None = None,
    exit_with_parent: bool = False,
) -> JsonObject:
    requested_start_process_ids = start_intent_process_ids or []
    if len(set(requested_start_process_ids)) != len(requested_start_process_ids) or any(
        not process_id_belongs_to(session_id, process_id)
        for process_id in requested_start_process_ids
    ):
        raise ProcessProtocolError(
            "invalid_request", "start intent process IDs must be unique and belong to the Session"
        )
    client = _open_client(
        session_id, state_root, bundle_digest, limit, idle_timeout_seconds, exit_with_parent
    )
    records: list[JsonObject] = []
    seen_process_ids: set[str] = set()
    unresolved_start_process_ids: set[str] = set()
    after_process_id: str | None = None
    while True:
        payload: JsonObject = {
            "paginate": True,
            "startIntentProcessIds": cast(list[JsonValue], requested_start_process_ids),
            "owner": owner,
        }
        if after_process_id is not None:
            payload["afterProcessId"] = after_process_id
        page = client.request("process_list", payload)
        raw_records = page.get("processes")
        if not isinstance(raw_records, list):
            raise _invalid_list_response("processes must be an array")
        raw_unresolved_start_process_ids = page.get("unresolvedStartProcessIds")
        if (
            not isinstance(raw_unresolved_start_process_ids, list)
            or not all(isinstance(item, str) for item in raw_unresolved_start_process_ids)
            or len(set(raw_unresolved_start_process_ids)) != len(raw_unresolved_start_process_ids)
            or not set(raw_unresolved_start_process_ids) <= set(requested_start_process_ids)
        ):
            raise _invalid_list_response(
                "unresolved start intent IDs must be a unique requested subset"
            )
        unresolved_start_process_ids.update(cast(list[str], raw_unresolved_start_process_ids))

        last_process_id = after_process_id
        for raw_record in raw_records:
            if not isinstance(raw_record, dict):
                raise _invalid_list_response("each process must be an object")
            record = cast(JsonObject, raw_record)
            process_id = record.get("processId")
            if (
                not isinstance(process_id, str)
                or not process_id
                or not process_id_belongs_to(session_id, process_id)
                or process_id in seen_process_ids
                or (last_process_id is not None and process_id <= last_process_id)
            ):
                raise _invalid_list_response("process IDs must be unique and increasing")
            seen_process_ids.add(process_id)
            last_process_id = process_id
            records.append(record)

        if "nextAfterProcessId" not in page:
            raise _invalid_list_response("nextAfterProcessId is required")
        next_after_process_id = page["nextAfterProcessId"]
        if next_after_process_id is None:
            return {
                "processes": cast(list[JsonValue], records),
                "unresolvedStartProcessIds": cast(
                    list[JsonValue], sorted(unresolved_start_process_ids)
                ),
            }
        if (
            not isinstance(next_after_process_id, str)
            or not next_after_process_id
            or not process_id_belongs_to(session_id, next_after_process_id)
            or not raw_records
            or next_after_process_id != last_process_id
            or (after_process_id is not None and next_after_process_id <= after_process_id)
        ):
            raise _invalid_list_response("pagination cursor must advance to the last process ID")
        after_process_id = next_after_process_id


def process_stop(
    *,
    session_id: str,
    action_id: str,
    call_id: str,
    process_id: str,
    owner: ProcessOwner = DEFAULT_PROCESS_OWNER,
    limit: int,
    state_root: str | Path | None = None,
    bundle_digest: str | None = None,
    idle_timeout_seconds: float | None = None,
    exit_with_parent: bool = False,
) -> JsonObject:
    return _open_client(
        session_id, state_root, bundle_digest, limit, idle_timeout_seconds, exit_with_parent
    ).request(
        "process_stop",
        {
            "operationId": operation_id_for("stop", session_id, action_id, call_id),
            "processId": process_id,
            "owner": owner,
        },
    )


def process_wait(
    *,
    session_id: str,
    after_cursor: int,
    wait_ms: int,
    limit: int,
    state_root: str | Path | None = None,
    bundle_digest: str | None = None,
    idle_timeout_seconds: float | None = None,
    exit_with_parent: bool = False,
) -> JsonObject:
    return _open_client(
        session_id, state_root, bundle_digest, limit, idle_timeout_seconds, exit_with_parent
    ).request(
        "process_wait",
        {"afterCursor": after_cursor, "waitMs": wait_ms},
    )


def process_dispose(
    *,
    session_id: str,
    targets: dict[str, str],
    limit: int,
    state_root: str | Path | None = None,
    bundle_digest: str | None = None,
) -> JsonObject:
    client = _client(session_id, state_root, bundle_digest, process_limit=limit)
    shutdown = client.shutdown()
    start_nonce = shutdown.get("startNonce")
    if shutdown.get("shutdown") is not True or not isinstance(start_nonce, str):
        raise ProcessServerError(
            "invalid_process_server_response",
            "process server returned an invalid shutdown response",
        )
    store = ProcessStore(client.state_directory.path, session_id)
    shutdown_confirmed = bool(start_nonce)
    processes: list[JsonValue] = []
    for process_id, target in targets.items():
        if target not in {"running_record", "abandoned_start"}:
            raise ProcessServerError(
                "invalid_request",
                "process disposal target must be running_record or abandoned_start",
            )
        record = store.get_process(process_id)
        if record is None:
            if store.has_unresolved_start_intent(process_id):
                status = "orphaned"
            elif shutdown_confirmed or target == "abandoned_start":
                status = "stopped"
            else:
                status = "orphaned"
            processes.append(
                {
                    "processId": process_id,
                    "status": status,
                    "exitCode": None,
                }
            )
            continue
        processes.append(
            {
                "processId": cast(JsonValue, record.get("processId")),
                "status": cast(JsonValue, record.get("status")),
                "exitCode": cast(JsonValue, record.get("exitCode")),
            }
        )
    return {
        "processes": processes,
        "shutdownConfirmed": shutdown_confirmed,
    }


def execute(operation: str, request: Mapping[str, object]) -> JsonObject:
    """Execute one process operation and preserve its typed protocol result."""

    operations: dict[BackgroundProcessOperation, _ProcessOperationHandler] = {
        "process_start": process_start,
        "process_output": process_output,
        "process_write": process_write,
        "process_list": process_list,
        "process_stop": process_stop,
        "process_wait": process_wait,
        "process_dispose": process_dispose,
    }
    if operation not in operations:
        raise ValueError(f"unsupported process helper operation: {operation}")
    handler = operations[cast(BackgroundProcessOperation, operation)]
    try:
        return success(handler(**request))
    except ProcessProtocolError as error:
        return failure(error)


def _open_client(
    session_id: str,
    state_root: str | Path | None,
    bundle_digest: str | None,
    limit: int,
    timeout: float | None,
    exit_with_parent: bool,
) -> ProcessClient:
    # Only the options set reach `_client`: the in-process `_client` fakes of the tests take
    # neither.
    options: dict[str, Any] = {}
    if timeout is not None:
        options["idle_timeout_seconds"] = timeout
    if exit_with_parent:
        options["exit_with_parent"] = True
    return _client(session_id, state_root, bundle_digest, process_limit=limit, **options)


def _client(
    session_id: str,
    state_root: str | Path | None,
    bundle_digest: str | None,
    *,
    process_limit: int,
    idle_timeout_seconds: float | None = None,
    exit_with_parent: bool = False,
) -> ProcessClient:
    if bundle_digest is None:
        from .. import BUNDLE_DIGEST

        bundle_digest = BUNDLE_DIGEST
    return ProcessClient(
        session_id=session_id,
        state_root=state_root,
        bundle_digest=bundle_digest,
        process_limit=process_limit,
        idle_timeout_seconds=idle_timeout_seconds,
        exit_with_parent=exit_with_parent,
    )


def _invalid_list_response(message: str) -> ProcessServerError:
    return ProcessServerError("invalid_process_server_response", message)


__all__ = [
    "PROTOCOL_VERSION",
    "ProcessClient",
    "ProcessServerError",
    "execute",
    "operation_id_for",
    "process_dispose",
    "process_id_for",
    "process_list",
    "process_output",
    "process_start",
    "process_stop",
    "process_wait",
    "process_write",
]

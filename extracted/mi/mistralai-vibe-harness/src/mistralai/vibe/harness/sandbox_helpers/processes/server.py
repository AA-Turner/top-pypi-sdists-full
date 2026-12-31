"""Authenticated loopback server that owns background processes."""

import argparse
import base64
import binascii
import collections
import contextlib
import hmac
import logging
import math
import os
import secrets
import socketserver
import subprocess
import threading
import time
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import cast

from ..path_policy import native_path_spelling
from ..process_tree import PROCESS_SERVER_PARENT_ENV
from .backend import ProcessBackend, ProcessHandle

if os.name == "nt":
    from .windows import WindowsProcessBackend

    _PROCESS_BACKEND: ProcessBackend = WindowsProcessBackend()
else:
    from .posix import PosixProcessBackend

    _PROCESS_BACKEND = PosixProcessBackend()
from .protocol import (
    DEFAULT_OUTPUT_PAGE_BYTES,
    MAX_FRAME_BYTES,
    MAX_OUTPUT_PAGE_BYTES,
    PROCESS_CLIENT_RESPONSE_TIMEOUT_SECONDS,
    PROCESS_RESPONSE_MARGIN_SECONDS,
    PROCESS_SERVER_HOST,
    PROCESS_SERVER_MARKER,
    PROCESS_SERVER_STARTUP_PROGRESS_ENV,
    PROCESS_SERVER_TOKEN_ENV,
    PROCESS_STOP_GRACE_SECONDS,
    PROTOCOL_VERSION,
    TERMINAL_PROCESS_STATUSES,
    Endpoint,
    JsonObject,
    JsonValue,
    ProcessOwner,
    ProcessProtocolError,
    decode_frame,
    direct_argv,
    encode_frame,
    failure,
    optional_env_base,
    optional_int,
    optional_process_owner,
    optional_process_stdio,
    optional_str,
    process_id_belongs_to,
    process_shutdown_response_timeout_seconds,
    process_stop_response_timeout_seconds,
    require_bool,
    require_command_environment,
    require_int,
    require_object,
    require_str,
    require_version_payload,
    speaks_protocol_version,
    success,
)
from .store import ProcessStore, atomic_write_json, read_json, resolve_state_directory

_REQUEST_IO_TIMEOUT_SECONDS = 10.0
# How often the drain reads stderr while it waits for a process whose output ended.
_STDERR_READ_SECONDS = 0.05
# Why a disposal did not finalize a handle whose group ended, or whose stop failed.
_GROUP_NOT_TERMINAL = "owned process group did not become terminal"
_DRAIN_NOT_FINALIZED = "owned process group ended but its output drain did not finish in time"
# Finished pipes processes whose stderr tail the server keeps in memory. A restarted
# server has no tails: they are diagnostics, not recovery state.
_FINISHED_STDERR_TAILS = 64
# The bundled helper has only the standard library. The client sends the daemon's stderr to
# the `server.log` file in its state directory.
logger = logging.getLogger(__name__)
_STRIPPED_BASE_ENV_KEYS = frozenset(
    {PROCESS_SERVER_TOKEN_ENV, PROCESS_SERVER_PARENT_ENV, PROCESS_SERVER_STARTUP_PROGRESS_ENV}
)


class _StartupProgressWriter:
    def __init__(
        self,
        path: Path,
        *,
        flush_interval_seconds: float = 0.25,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._path = path
        self._temp_path = path.with_name(f"{path.name}.tmp")
        self._interval = flush_interval_seconds
        self._clock = clock
        self._completed = 0
        self._last_flush = clock()

    def record_unit(self) -> None:
        self._completed += 1
        now = self._clock()
        if now - self._last_flush < self._interval:
            return
        try:
            fd = os.open(self._temp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="ascii") as handle:
                handle.write(f"{self._completed}\n")
            os.replace(self._temp_path, self._path)
        except OSError:
            return
        self._last_flush = now


class ProcessServer:
    """Own live handles and serialize their durable Session projection."""

    def __init__(
        self,
        *,
        session_id: str,
        token: str,
        bundle_digest: str,
        start_nonce: str,
        store: ProcessStore,
        backend: ProcessBackend,
        process_limit: int = 8,
        idle_timeout_seconds: float | None = None,
        idle_clock: Callable[[], float] = time.monotonic,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if process_limit < 1:
            raise ValueError("process_limit must be positive")
        if idle_timeout_seconds is not None and (
            not math.isfinite(idle_timeout_seconds) or idle_timeout_seconds <= 0
        ):
            raise ValueError("idle_timeout_seconds must be positive and finite")
        self.session_id = session_id
        self.token = token
        self.bundle_digest = bundle_digest
        self.start_nonce = start_nonce
        self.store = store
        self.backend = backend
        self.process_limit = process_limit
        self.idle_timeout_seconds = idle_timeout_seconds
        self._condition = threading.Condition(threading.RLock())
        self._handles: dict[str, ProcessHandle] = {}
        # Handles whose drain read the end of the output, but did not finalize them yet.
        self._ended_outputs: dict[str, ProcessHandle] = {}
        self._finished_stderr_tails: collections.OrderedDict[str, bytes] = collections.OrderedDict()
        self._starting_processes = 0
        self._active_operations = 0
        self._idle_clock = idle_clock
        self._idle_since: float | None = idle_clock()
        # The clock of the deadlines of stops and disposals.
        self._clock = clock
        self._shutting_down = False
        self._shutdown_started_at: float | None = None
        self._shutdown_complete = threading.Event()

    @property
    def shutting_down(self) -> bool:
        with self._condition:
            return self._shutting_down

    def dispatch(self, frame: JsonObject) -> JsonObject:
        self._authenticate(frame)
        frame_type = require_str(frame, "type")
        if frame_type == "handshake":
            with self._condition:
                if self._shutting_down:
                    raise ProcessProtocolError(
                        "process_server_shutting_down",
                        "process server is shutting down",
                    )
                self._update_idle_since_locked(reset=True)
            return {
                "protocolVersion": PROTOCOL_VERSION,
                "bundleDigest": self.bundle_digest,
                "startNonce": self.start_nonce,
            }
        if frame_type == "shutdown":
            self.begin_shutdown(frame)
            try:
                return self.complete_shutdown()
            finally:
                self.finish_shutdown_response()
        if frame_type != "operation":
            raise ProcessProtocolError("invalid_request", f"unsupported frame type: {frame_type}")

        client_version = require_int(frame, "protocolVersion", minimum=1)
        if not speaks_protocol_version(client_version):
            raise ProcessProtocolError(
                "incompatible_process_server",
                "process-server protocol version is incompatible",
                details={
                    "clientProtocolVersion": client_version,
                    "serverProtocolVersion": PROTOCOL_VERSION,
                    "bundleDigest": self.bundle_digest,
                    "startNonce": self.start_nonce,
                },
            )
        operation = require_str(frame, "operation")
        payload = require_object(frame.get("payload"), "payload")
        require_version_payload(client_version, payload)
        operations = {
            "process_start": self.start,
            "process_output": self.output,
            "process_write": self.write,
            "process_list": self.list_processes,
            "process_stop": self.stop,
            "process_wait": self.wait,
        }
        handler = operations.get(operation)
        if handler is None:
            raise ProcessProtocolError("invalid_request", f"unsupported operation: {operation}")
        with self._condition:
            if self._shutting_down:
                raise ProcessProtocolError(
                    "process_server_shutting_down",
                    "process server is shutting down",
                )
            self._active_operations += 1
            self._idle_since = None
        try:
            return handler(payload)
        finally:
            with self._condition:
                self._active_operations -= 1
                self._update_idle_since_locked()
                self._condition.notify_all()

    def begin_shutdown(self, frame: JsonObject) -> None:
        self._authenticate(frame)
        if require_str(frame, "type") != "shutdown":
            raise ProcessProtocolError("invalid_request", "expected a shutdown frame")
        if require_str(frame, "startNonce") != self.start_nonce:
            raise ProcessProtocolError(
                "server_instance_mismatch",
                "shutdown named a different process-server instance",
            )
        with self._condition:
            if self._shutting_down:
                raise ProcessProtocolError(
                    "process_server_shutting_down",
                    "process server is already shutting down",
                )
            self._start_shutdown_locked()

    def reset_idle_timer(self) -> None:
        with self._condition:
            self._update_idle_since_locked(reset=True)

    def begin_idle_timeout_shutdown(self) -> bool:
        if self.idle_timeout_seconds is None:
            return False
        with self._condition:
            if self._shutting_down or not self._update_idle_since_locked():
                return False
            assert self._idle_since is not None
            if self._idle_clock() - self._idle_since < self.idle_timeout_seconds:
                return False
            self._start_shutdown_locked()
            return True

    def begin_parent_exit_shutdown(self) -> bool:
        """Start a shutdown that stops every process, as the process that started this server
        ended: no client of this server is left to stop them."""
        with self._condition:
            if self._shutting_down:
                return False
            self._start_shutdown_locked()
            return True

    def _start_shutdown_locked(self) -> None:
        self._shutting_down = True
        self._shutdown_started_at = self._clock()
        self._condition.notify_all()

    def _update_idle_since_locked(self, *, reset: bool = False) -> bool:
        if self._handles or self._starting_processes or self._active_operations:
            self._idle_since = None
            return False
        if reset or self._idle_since is None:
            self._idle_since = self._idle_clock()
        return True

    def complete_shutdown(self) -> JsonObject:
        with self._condition:
            while self._active_operations:
                self._condition.wait()
        self.dispose(started_at=self._shutdown_started_at)
        self.store.confirm_shutdown(self.start_nonce)
        return {"startNonce": self.start_nonce, "shutdown": True}

    def finish_shutdown_response(self) -> None:
        self._shutdown_complete.set()

    def wait_for_shutdown(self) -> None:
        self._shutdown_complete.wait()

    def _authenticate(self, frame: JsonObject) -> None:
        token = require_str(frame, "token")
        if not token.isascii() or not hmac.compare_digest(token, self.token):
            raise ProcessProtocolError("authentication_failed", "invalid process-server token")
        if require_str(frame, "sessionId") != self.session_id:
            raise ProcessProtocolError(
                "foreign_session", "process server belongs to another Session"
            )

    def start(self, payload: JsonObject) -> JsonObject:
        operation_id = require_str(payload, "operationId")
        process_id = require_str(payload, "processId")
        self._check_process_session(process_id)
        command = require_str(payload, "command")
        command_environment = require_command_environment(payload, "commandEnvironment")
        if command_environment not in self.backend.command_environments:
            raise ProcessProtocolError(
                "unsupported_command_environment",
                f"the process server does not support {command_environment}",
            )
        cwd = native_path_spelling(optional_str(payload, "cwd"))
        stdio = optional_process_stdio(payload, "stdio")
        env_base = optional_env_base(payload, "envBase")
        if env_base not in self.backend.env_bases:
            raise ProcessProtocolError(
                "unsupported_env_base",
                f"the process server does not support envBase {env_base} on this platform",
            )
        owner = optional_process_owner(payload, "owner")
        if "\0" in command or "\0" in cwd:
            raise ProcessProtocolError("invalid_request", "command and cwd must not contain NUL")
        if command_environment == "direct":
            direct_argv(command)
        env = _string_mapping(payload.get("env", {}), "env")
        base_env: dict[str, str] | None = None
        if "baseEnv" in payload:
            if env_base == "clean":
                raise ProcessProtocolError(
                    "invalid_request", "baseEnv cannot be combined with envBase clean"
                )
            base_env = {
                k: v
                for k, v in _string_mapping(payload["baseEnv"], "baseEnv").items()
                if k.upper() not in _STRIPPED_BASE_ENV_KEYS
            }
        _validate_subprocess_text(command, cwd, env, base_env)
        record: JsonObject = {
            "processId": process_id,
            "command": command,
            "status": "running",
            "exitCode": None,
            "outputPath": None,
            "owner": owner,
            # Wall-clock time, wrong when the sandbox's clock is: good for a time window,
            # not for ordering starts.
            "startedAtUnixMs": time.time_ns() // 1_000_000,
        }

        with self._condition:
            self._validate_operation_identity(operation_id, "start", process_id)
            if stored_receipt := self.store.get_receipt(operation_id):
                return stored_receipt
            if self.store.get_intent(operation_id) is not None:
                raise self._leave_indeterminate_operation_unresolved(operation_id, process_id)
            if self.store.get_process(
                process_id
            ) is not None or self.store.has_unresolved_start_intent(process_id):
                raise ProcessProtocolError(
                    "process_identity_conflict",
                    "process identity already exists without a start receipt",
                )
            live_count = (
                sum(handle.group_is_alive() for handle in self._handles.values())
                + self._starting_processes
            )
            if live_count >= self.process_limit:
                raise ProcessProtocolError(
                    "process_limit_reached",
                    f"live process limit {self.process_limit} reached",
                    details={"limit": self.process_limit},
                )
            self.store.begin_operation(
                operation_id,
                {
                    "kind": "start",
                    "processId": process_id,
                    "commandEnvironment": command_environment,
                    "record": record,
                },
            )
            self._starting_processes += 1
        try:
            handle = self.backend.start_process(
                command,
                command_environment=command_environment,
                cwd=cwd,
                env=env,
                base_env=base_env,
                env_base=env_base,
                stdio=stdio,
            )
        except ProcessProtocolError:
            # A backend raises it before it starts anything, so a retry can run the start.
            with self._condition:
                self._starting_processes -= 1
                self.store.abandon_operation(operation_id)
                self._condition.notify_all()
            raise
        except (OSError, subprocess.SubprocessError):
            with self._condition:
                self._starting_processes -= 1
                record["status"] = "failed"
                self.store.put_process(record)
                receipt: JsonObject = {"processId": process_id, "status": "failed"}
                self.store.complete_operation(operation_id, receipt)
                self._condition.notify_all()
                return receipt
        except BaseException:
            with self._condition:
                self._starting_processes -= 1
                self._condition.notify_all()
            raise
        with self._condition:
            self._starting_processes -= 1
            self._handles[process_id] = handle
            self.store.put_process(record)
            receipt = {"processId": process_id, "status": "running"}
            self.store.complete_operation(operation_id, receipt)
            threading.Thread(
                target=self._drain_process,
                args=(process_id, handle),
                name=f"process-output-{process_id}",
                daemon=True,
            ).start()
            self._condition.notify_all()
            return receipt

    def output(self, payload: JsonObject) -> JsonObject:
        process_id = require_str(payload, "processId")
        from_value = optional_str(payload, "from", default="start")
        if from_value not in {"start", "end"}:
            raise ProcessProtocolError("invalid_request", "from must be start or end")
        cursor = optional_int(payload, "cursor", default=0)
        wait_ms = optional_int(payload, "waitMs", default=0)
        requested_max_bytes = optional_int(
            payload,
            "maxBytes",
            default=DEFAULT_OUTPUT_PAGE_BYTES,
            minimum=1,
        )
        max_bytes = min(requested_max_bytes, MAX_OUTPUT_PAGE_BYTES)
        owner = optional_process_owner(payload, "owner")
        deadline = time.monotonic() + wait_ms / 1000

        with self._condition:
            record = self._require_process(process_id)
            self._check_process_owner(process_id, owner)
            retained = self.store.output_range(process_id)
            if from_value == "start" and cursor > retained.end:
                raise ProcessProtocolError(
                    "invalid_cursor",
                    "cursor is greater than bytesAvailable",
                    details={"cursor": cursor, "bytesAvailable": retained.end},
                )
            while (
                from_value == "start"
                and cursor == retained.end
                and record["status"] not in TERMINAL_PROCESS_STATUSES
                and not self._shutting_down
                and wait_ms > 0
            ):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                self._condition.wait(remaining)
                record = self._require_process(process_id)
                retained = self.store.output_range(process_id)

            if from_value == "end":
                read_start = max(retained.start, retained.end - max_bytes)
                page, bytes_available = self.store.read_output(
                    process_id,
                    cursor=read_start,
                    max_bytes=max_bytes,
                )
                page = page[
                    _whole_characters(page, skip_partial_start=read_start > 0, keep_end=True)
                ]
                next_cursor = bytes_available
                has_more = read_start > retained.start
                truncated_before = retained.start > 0
            else:
                read_start = max(cursor, retained.start)
                page, bytes_available = self.store.read_output(
                    process_id,
                    cursor=read_start,
                    max_bytes=max_bytes,
                )
                # The end of the retained output can be a character that the process
                # still writes, so only a page that the size limit cuts drops its last
                # incomplete character. The next page starts at that character.
                whole = _whole_characters(
                    page,
                    skip_partial_start=cursor < retained.start,
                    keep_end=read_start + len(page) == bytes_available,
                )
                next_cursor = read_start + whole.stop
                page = page[whole]
                has_more = next_cursor < bytes_available
                truncated_before = cursor < retained.start
            result: JsonObject = {
                "processId": process_id,
                "status": cast(JsonValue, record["status"]),
                "exitCode": cast(JsonValue, record["exitCode"]),
                "output": page.decode("utf-8", "replace"),
                # The page as written: the output may not be UTF-8 at all.
                "outputBase64": base64.b64encode(page).decode("ascii"),
                "outputStartCursor": retained.start,
                "nextCursor": next_cursor,
                "bytesAvailable": bytes_available,
                "hasMore": has_more,
                "truncatedBefore": truncated_before,
            }
            # Only a finished process reports its tail, so a reader that polls a running
            # process does not copy up to `STDERR_TAIL_BYTES` into every page.
            if record["status"] != "running":
                stderr_tail = self._finished_stderr_tail(process_id)
                if stderr_tail is not None:
                    result["stderrTail"] = stderr_tail
            return result

    def write(self, payload: JsonObject) -> JsonObject:
        operation_id = require_str(payload, "operationId")
        process_id = require_str(payload, "processId")
        self._check_process_session(process_id)
        owner = optional_process_owner(payload, "owner")
        data = _write_bytes(payload, self.backend)
        with self._condition:
            self._check_process_owner(process_id, owner)
            self._validate_operation_identity(operation_id, "write", process_id)
            if receipt := self.store.get_receipt(operation_id):
                return _receipt_result(receipt)
            if self.store.get_intent(operation_id) is not None:
                raise self._complete_indeterminate_operation_with_error(operation_id, process_id)
            record = self._require_process(process_id)
            handle = self._handles.get(process_id)
            if record["status"] != "running" or handle is None or not handle.group_is_alive():
                raise ProcessProtocolError("process_not_running", "process is not running")
            if "control" in payload and handle.stdio == "pipes":
                raise ProcessProtocolError(
                    "invalid_request",
                    "control keys need a terminal, and this process uses pipes",
                )
            self.store.begin_operation(
                operation_id,
                {"kind": "write", "processId": process_id},
            )
        try:
            written = handle.write(data)
        except OSError:
            with self._condition:
                raise self._complete_indeterminate_operation_with_error(
                    operation_id, process_id
                ) from None
        with self._condition:
            if receipt := self.store.get_receipt(operation_id):
                return _receipt_result(receipt)
            if written == 0 and data and handle.stdio == "pipes":
                # A stored 0-byte receipt would answer every retry of this write, also after
                # the process reads again. No byte was written, so a retry can run it.
                self.store.abandon_operation(operation_id)
                raise ProcessProtocolError(
                    "process_input_full",
                    "the process did not read its input in time, so nothing was written",
                    details={"processId": process_id},
                )
            receipt = {
                "processId": process_id,
                "status": "running",
                "bytesWritten": written,
            }
            self.store.complete_operation(operation_id, receipt)
            return receipt

    def list_processes(self, payload: JsonObject) -> JsonObject:
        start_intent_process_ids = _start_intent_process_ids(payload)
        for process_id in start_intent_process_ids:
            self._check_process_session(process_id)
        owner = optional_process_owner(payload, "owner")
        with self._condition:
            records = sorted(
                (record for record in self.store.processes() if _record_owner(record) == owner),
                key=lambda item: str(item["processId"]),
            )
            unresolved_start_process_ids = [
                process_id
                for process_id in start_intent_process_ids
                if self.store.has_unresolved_start_intent(process_id)
            ]
        public_records = [_public_record(record) for record in records]
        if not require_bool(payload, "paginate"):
            raise ProcessProtocolError("invalid_request", "paginate must be true")

        if "afterProcessId" in payload:
            after_process_id = require_str(payload, "afterProcessId")
            self._check_process_session(after_process_id)
            process_ids = {str(record["processId"]) for record in public_records}
            if after_process_id not in process_ids:
                raise ProcessProtocolError(
                    "invalid_cursor",
                    "afterProcessId is not a retained process ID",
                )
            public_records = [
                record for record in public_records if str(record["processId"]) > after_process_id
            ]

        if not public_records:
            return {
                "processes": [],
                "nextAfterProcessId": None,
                "unresolvedStartProcessIds": cast(list[JsonValue], unresolved_start_process_ids),
            }

        page: JsonObject | None = None
        lower = 1
        upper = len(public_records)
        while lower <= upper:
            end = (lower + upper) // 2
            candidate = public_records[:end]
            has_more = end < len(public_records)
            candidate_result: JsonObject = {
                "processes": cast(list[JsonValue], candidate),
                "nextAfterProcessId": candidate[-1]["processId"] if has_more else None,
                "unresolvedStartProcessIds": cast(list[JsonValue], unresolved_start_process_ids),
            }
            try:
                encode_frame(success(candidate_result))
            except ProcessProtocolError as error:
                if error.code != "frame_too_large":
                    raise
                upper = end - 1
            else:
                page = candidate_result
                lower = end + 1
        if page is None:
            raise ProcessProtocolError(
                "process_list_record_too_large",
                "one process record exceeds the process-server frame limit",
                details={"processId": cast(JsonValue, public_records[0]["processId"])},
            )
        return page

    def stop(self, payload: JsonObject) -> JsonObject:
        # The client waits for the answer from when it sent the request.
        deadline = (
            self._clock()
            + process_stop_response_timeout_seconds(PROCESS_CLIENT_RESPONSE_TIMEOUT_SECONDS)
            - PROCESS_RESPONSE_MARGIN_SECONDS
        )
        operation_id = require_str(payload, "operationId")
        process_id = require_str(payload, "processId")
        self._check_process_session(process_id)
        owner = optional_process_owner(payload, "owner")
        with self._condition:
            self._check_process_owner(process_id, owner)
            self._validate_operation_identity(operation_id, "stop", process_id)
            if receipt := self.store.get_receipt(operation_id):
                return _receipt_result(receipt)
            if self.store.get_intent(operation_id) is not None:
                raise self._complete_indeterminate_operation_with_error(operation_id, process_id)
            record = self._require_process(process_id)
            self.store.begin_operation(operation_id, {"kind": "stop", "processId": process_id})
            handle = self._handles.get(process_id)
            if record["status"] == "running" and handle is None:
                record["status"] = "orphaned"
                record["exitCode"] = None
                self.store.put_process(record)
                self._condition.notify_all()

        if record["status"] in {"running", "orphaned"} and handle is not None:
            try:
                handle.stop(PROCESS_STOP_GRACE_SECONDS)
            except (OSError, subprocess.SubprocessError):
                with self._condition:
                    raise self._leave_indeterminate_operation_unresolved(
                        operation_id, process_id
                    ) from None
            group_ended_at = self._clock()
            if (
                self._wait_for_handle_finalization(process_id, handle, group_ended_at, deadline)
                is not None
            ):
                with self._condition:
                    raise self._leave_indeterminate_operation_unresolved(operation_id, process_id)
            with self._condition:
                record = self._require_process(process_id)

        with self._condition:
            if receipt := self.store.get_receipt(operation_id):
                return _receipt_result(receipt)
            record = self._require_process(process_id)
            if record["status"] == "running":
                raise self._leave_indeterminate_operation_unresolved(operation_id, process_id)
            receipt = {
                "processId": process_id,
                "status": cast(JsonValue, record["status"]),
                "exitCode": cast(JsonValue, record["exitCode"]),
            }
            self.store.complete_operation(operation_id, receipt)
            return receipt

    def wait(self, payload: JsonObject) -> JsonObject:
        after_cursor = optional_int(payload, "afterCursor", default=0)
        wait_ms = optional_int(payload, "waitMs", default=0)
        deadline = time.monotonic() + wait_ms / 1000
        with self._condition:
            if after_cursor > self.store.change_cursor:
                raise ProcessProtocolError(
                    "invalid_cursor",
                    "afterCursor is greater than the Session change cursor",
                    details={
                        "afterCursor": after_cursor,
                        "changeCursor": self.store.change_cursor,
                    },
                )
            while (
                after_cursor == self.store.change_cursor and not self._shutting_down and wait_ms > 0
            ):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                self._condition.wait(remaining)
            return {"changeCursor": self.store.change_cursor}

    def dispose(self, *, started_at: float | None = None) -> None:
        """Stop every process and wait for its record to be final.

        A shutdown's client waits for the answer from `started_at`, when the shutdown began.
        """
        deadline = (
            (self._clock() if started_at is None else started_at)
            + process_shutdown_response_timeout_seconds(
                self.process_limit, PROCESS_CLIENT_RESPONSE_TIMEOUT_SECONDS
            )
            - PROCESS_RESPONSE_MARGIN_SECONDS
        )
        stop_errors: dict[str, str] = {}
        groups_ended_at: dict[str, float] = {}
        with self._condition:
            handles = list(self._handles.items())
        for process_id, handle in handles:
            try:
                handle.stop(PROCESS_STOP_GRACE_SECONDS)
            except (OSError, subprocess.SubprocessError) as error:
                stop_errors[process_id] = str(error)
                if not _group_ended(handle):
                    continue
            groups_ended_at[process_id] = self._clock()

        # The drains run at once, so each has until the one deadline, however long the
        # waits for the others before it took.
        failures: list[JsonValue] = []
        for process_id, handle in handles:
            if process_id in groups_ended_at:
                failure = self._wait_for_handle_finalization(
                    process_id, handle, groups_ended_at[process_id], deadline
                )
            else:
                # The stop failed and the group lives on, so its drain does not end, unless
                # it already has.
                with self._condition:
                    finalized = self._handles.get(process_id) is not handle
                failure = None if finalized else _GROUP_NOT_TERMINAL
            if failure is not None:
                failures.append(
                    {
                        "processId": process_id,
                        "message": stop_errors.get(process_id, failure),
                    }
                )
        with self._condition:
            self._condition.notify_all()
        if failures:
            raise ProcessProtocolError(
                "process_disposal_failed",
                "one or more owned process groups could not be stopped",
                details={"failures": failures},
            )

    def _wait_for_handle_finalization(
        self, process_id: str, handle: ProcessHandle, group_ended_at: float, deadline: float
    ) -> str | None:
        """Wait until the drain finalizes ``handle`` or ``deadline`` expires.

        Only the drain finalizes a record; ``deadline`` sits ``PROCESS_RESPONSE_MARGIN_SECONDS``
        before the caller's budget so timeouts still return a diagnostic.
        """
        with self._condition:
            while self._handles.get(process_id) is handle:
                remaining = deadline - self._clock()
                if remaining <= 0:
                    if self._ended_outputs.get(process_id) is handle:
                        return _DRAIN_NOT_FINALIZED
                    return (
                        f"{_GROUP_NOT_TERMINAL}: its output was still open "
                        f"{self._clock() - group_ended_at:.1f} s after the group ended"
                    )
                self._condition.wait(remaining)
            return None

    def _drain_process(self, process_id: str, handle: ProcessHandle) -> None:
        drain_error: BaseException | None = None
        try:
            while True:
                output = handle.read()
                if output is None:
                    continue
                if not output:
                    with self._condition:
                        self._ended_outputs[process_id] = handle
                    break
                with self._condition:
                    self.store.append_output(process_id, output)
                    self._condition.notify_all()
            exit_code = self._wait_reading_stderr(handle)
            self._keep_finished_stderr_tail(process_id, handle)
            with self._condition:
                record = self.store.get_process(process_id)
                if record is not None and record["status"] == "running":
                    if handle.stopping:
                        record["status"] = "stopped"
                        record["exitCode"] = None
                    else:
                        record["status"] = "completed" if exit_code == 0 else "failed"
                        record["exitCode"] = exit_code
                    self.store.put_process(record)
        except BaseException as error:
            drain_error = error
            stopped = False
            try:
                handle.stop(PROCESS_STOP_GRACE_SECONDS)
                stopped = True
            except BaseException:
                with contextlib.suppress(BaseException):
                    stopped = not handle.group_is_alive()
            with contextlib.suppress(BaseException):
                self._keep_finished_stderr_tail(process_id, handle)
            with self._condition:
                record = self.store.get_process(process_id)
                if record is not None and record["status"] == "running":
                    record["status"] = "stopped" if stopped else "orphaned"
                    record["exitCode"] = None
                    with contextlib.suppress(BaseException):
                        self.store.put_process(record)

        with self._condition:
            close_error: BaseException | None = None
            try:
                handle.close_terminal()
            except BaseException as error:
                close_error = error
            if self._handles.get(process_id) is handle:
                self._handles.pop(process_id)
            if self._ended_outputs.get(process_id) is handle:
                self._ended_outputs.pop(process_id)
            self._update_idle_since_locked()
            with contextlib.suppress(OSError, ProcessProtocolError):
                self.store.prune_terminal_output(self._handles.keys())
            self._condition.notify_all()
        if drain_error is not None:
            raise drain_error
        if close_error is not None:
            raise close_error

    @staticmethod
    def _wait_reading_stderr(handle: ProcessHandle) -> int:
        """Wait for the process and its group to exit, and keep reading stderr meanwhile.

        The output has ended, but the process or a descendant in its group can still write
        stderr. Nothing else reads that pipe now, so a writer would block on it once full,
        and the group would never exit.
        """
        while not handle.wait_for_group_exit(_STDERR_READ_SECONDS):
            handle.read_stderr()
        handle.read_stderr()
        return handle.wait()

    def _finished_stderr_tail(self, process_id: str) -> str | None:
        tail = self._finished_stderr_tails.get(process_id)
        if tail is None:
            return None
        whole = _whole_characters(tail, skip_partial_start=True, keep_end=True)
        return tail[whole].decode("utf-8", "replace")

    def _keep_finished_stderr_tail(self, process_id: str, handle: ProcessHandle) -> None:
        """Keep the tail before the record becomes terminal, so a reader that sees the end
        of the process also sees its tail."""
        if handle.stderr_tail is None:
            return
        with self._condition:
            self._finished_stderr_tails[process_id] = bytes(handle.stderr_tail)
            self._finished_stderr_tails.move_to_end(process_id)
            while len(self._finished_stderr_tails) > _FINISHED_STDERR_TAILS:
                self._finished_stderr_tails.popitem(last=False)

    def _require_process(self, process_id: str) -> JsonObject:
        self._check_process_session(process_id)
        record = self.store.get_process(process_id)
        if record is None:
            raise ProcessProtocolError("unknown_process", "process ID is unknown")
        return record

    def _check_process_owner(self, process_id: str, owner: ProcessOwner) -> None:
        """Answer another owner's process as unknown: a caller never learns that it exists."""
        record = self.store.get_process(process_id)
        if record is not None and _record_owner(record) != owner:
            raise ProcessProtocolError("unknown_process", "process ID is unknown")

    def _check_process_session(self, process_id: str) -> None:
        if not process_id_belongs_to(self.session_id, process_id):
            raise ProcessProtocolError("foreign_session", "process ID belongs to another Session")

    def _validate_operation_identity(
        self,
        operation_id: str,
        kind: str,
        process_id: str,
    ) -> None:
        intent = self.store.get_intent(operation_id)
        if intent is None:
            return
        if intent.get("kind") != kind or intent.get("processId") != process_id:
            raise ProcessProtocolError(
                "invalid_request",
                "operationId is already bound to another process operation",
            )

    def _leave_indeterminate_operation_unresolved(
        self,
        operation_id: str,
        process_id: str,
    ) -> ProcessProtocolError:
        record = self.store.get_process(process_id)
        if record is not None and record["status"] == "running":
            record["status"] = "orphaned"
            record["exitCode"] = None
            self.store.put_process(record)
            self._condition.notify_all()
        return ProcessProtocolError(
            "indeterminate_process_operation",
            "a previous process operation may have taken effect and cannot be repeated safely",
            details={"operationId": operation_id, "processId": process_id},
        )

    def _complete_indeterminate_operation_with_error(
        self,
        operation_id: str,
        process_id: str,
    ) -> ProcessProtocolError:
        error = ProcessProtocolError(
            "indeterminate_process_operation",
            "a previous process operation may have taken effect and cannot be repeated safely",
            details={"operationId": operation_id, "processId": process_id},
        )
        self.store.complete_operation_error(operation_id, error)
        return error


class _ThreadingServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = False
    process_server: ProcessServer
    endpoint_path: Path | None = None
    # Set when the server exits with the process that started it: whether that process ended.
    parent_ended: Callable[[], bool] | None = None

    def __init__(
        self, address: tuple[str, int], handler: type[socketserver.BaseRequestHandler]
    ) -> None:
        self._stop_accepting_lock = threading.Lock()
        super().__init__(address, handler)

    def stop_accepting(self) -> None:
        with self._stop_accepting_lock:
            if self.endpoint_path is not None:
                _remove_own_endpoint(self.endpoint_path, self.process_server.start_nonce)
                self.endpoint_path = None
            with contextlib.suppress(OSError):
                self.socket.close()

    def service_actions(self) -> None:
        # An error here would end serve_forever, and serve() would then stop
        # every running command; the next poll retries the reap.
        try:
            self.process_server.backend.reap_orphans()
        except Exception as error:
            logger.error(
                "process server orphan reaping failed: session_id=%s error_type=%s\n%s",
                self.process_server.session_id,
                type(error).__name__,
                "".join(traceback.format_tb(error.__traceback__)).rstrip(),
            )
        if self.parent_ended is not None and self.parent_ended():
            started = self.process_server.begin_parent_exit_shutdown()
            if started:
                logger.warning(
                    "process server stopping its processes, the process that started it ended: "
                    "session_id=%s",
                    self.process_server.session_id,
                )
        else:
            started = self.process_server.begin_idle_timeout_shutdown()
        if started:
            # shutdown() blocks until serve_forever() exits, so run it off this thread.
            threading.Thread(target=self._finish_own_shutdown, daemon=True).start()

    def _finish_own_shutdown(self) -> None:
        try:
            self.shutdown()
            self.stop_accepting()
            self.process_server.complete_shutdown()
        except ProcessProtocolError as error:
            # No client waits for this shutdown: the log is the only place that names what
            # could not be stopped.
            logger.error(
                "process server shutdown failed: session_id=%s code=%s details=%s",
                self.process_server.session_id,
                error.code,
                error.details,
            )
        finally:
            self.process_server.finish_shutdown_response()


class _RequestHandler(socketserver.StreamRequestHandler):
    def setup(self) -> None:
        self.request.settimeout(_REQUEST_IO_TIMEOUT_SECONDS)
        super().setup()

    def handle(self) -> None:
        server = cast(_ThreadingServer, self.server)
        shutdown_started = False
        frame: JsonObject = {}
        try:
            raw = self.rfile.readline(MAX_FRAME_BYTES + 2)
            if not raw or not raw.endswith(b"\n"):
                raise ProcessProtocolError(
                    "invalid_request", "process-server frame must end with newline"
                )
            frame = decode_frame(raw[:-1])
            if frame.get("type") == "shutdown":
                server.process_server.begin_shutdown(frame)
                shutdown_started = True
                server.shutdown()
                server.stop_accepting()
                result = server.process_server.complete_shutdown()
            else:
                result = server.process_server.dispatch(frame)
            response = success(result)
        except TimeoutError:
            response = failure(
                ProcessProtocolError(
                    "invalid_request",
                    "timed out waiting for a complete process-server frame",
                )
            )
        except ProcessProtocolError as error:
            response = failure(error)
        except Exception as error:
            # Names and stack frames only: the frame also holds the token and the command, and
            # the error's message can echo either.
            logger.error(
                "process server request failed: session_id=%s frame_type=%.64s operation=%.64s"
                " error_type=%s\n%s",
                server.process_server.session_id,
                frame.get("type"),
                frame.get("operation"),
                type(error).__name__,
                "".join(traceback.format_tb(error.__traceback__)).rstrip(),
            )
            response = failure(
                ProcessProtocolError(
                    "internal_process_server_error",
                    "process server failed while handling the request",
                )
            )
        try:
            encoded = encode_frame(response)
        except ProcessProtocolError:
            encoded = encode_frame(
                failure(
                    ProcessProtocolError(
                        "response_too_large",
                        "process-server response exceeds the frame limit",
                    )
                )
            )
        try:
            self.wfile.write(encoded)
            self.wfile.flush()
        finally:
            if shutdown_started:
                server.process_server.finish_shutdown_response()


def serve(
    *,
    session_id: str,
    state_root: str | Path | None,
    bundle_digest: str,
    token: str,
    process_limit: int,
    idle_timeout_seconds: float | None = None,
    idle_clock: Callable[[], float] = time.monotonic,
    parent_pid: int | None = None,
    startup_progress_path: str | Path | None = None,
) -> None:
    """Serve the Session's processes until a shutdown, the idle timeout, or, when `parent_pid`
    is set, the end of that process, the one that started this server."""
    parent_ended = None if parent_pid is None else _PROCESS_BACKEND.watch_parent(parent_pid)
    _PROCESS_BACKEND.configure_process_server()
    state_directory = resolve_state_directory(session_id, state_root)
    lifetime_lock = state_directory.path / "server.lock"
    lock_descriptor = os.open(lifetime_lock, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            _PROCESS_BACKEND.lock_file(lock_descriptor, blocking=False)
        except BlockingIOError as error:
            raise ProcessProtocolError(
                "server_already_running", "process server is already running"
            ) from error

        store = ProcessStore(state_directory.path, session_id)
        progress = (
            _StartupProgressWriter(Path(startup_progress_path))
            if startup_progress_path is not None
            else None
        )
        store.recover(on_progress=None if progress is None else progress.record_unit)
        start_nonce = secrets.token_hex(16)
        process_server = ProcessServer(
            session_id=session_id,
            token=token,
            bundle_digest=bundle_digest,
            start_nonce=start_nonce,
            store=store,
            backend=_PROCESS_BACKEND,
            process_limit=process_limit,
            idle_timeout_seconds=idle_timeout_seconds,
            idle_clock=idle_clock,
        )
        with _ThreadingServer((PROCESS_SERVER_HOST, 0), _RequestHandler) as network_server:
            network_server.process_server = process_server
            network_server.parent_ended = parent_ended
            endpoint = Endpoint(
                host=PROCESS_SERVER_HOST,
                port=network_server.server_address[1],
                token=token,
                protocol_version=PROTOCOL_VERSION,
                bundle_digest=bundle_digest,
                start_nonce=start_nonce,
                server_pid=os.getpid(),
                degraded_state_root=state_directory.degraded,
                process_limit=process_limit,
            )
            endpoint_path = state_directory.path / "endpoint.json"
            network_server.endpoint_path = endpoint_path
            store.clear_shutdown_confirmation()
            atomic_write_json(endpoint_path, endpoint.to_json())
            process_server.reset_idle_timer()
            try:
                network_server.serve_forever(poll_interval=0.05)
            finally:
                network_server.stop_accepting()
                if process_server.shutting_down:
                    process_server.wait_for_shutdown()
                else:
                    process_server.dispose()
    finally:
        os.close(lock_descriptor)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m ...sandbox_helpers.processes.server")
    parser.add_argument(PROCESS_SERVER_MARKER, action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--state-root")
    parser.add_argument("--bundle-digest", required=True)
    parser.add_argument("--process-limit", required=True, type=int)
    parser.add_argument("--idle-timeout-seconds", type=float)
    parser.add_argument("--parent-pid", type=int)
    arguments = parser.parse_args(argv)
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    token = os.environ.pop(PROCESS_SERVER_TOKEN_ENV, None)
    startup_progress_path = os.environ.pop(PROCESS_SERVER_STARTUP_PROGRESS_ENV, None)
    if not token:
        parser.error(f"{PROCESS_SERVER_TOKEN_ENV} is required")
    serve(
        session_id=arguments.session_id,
        state_root=arguments.state_root,
        bundle_digest=arguments.bundle_digest,
        token=token,
        process_limit=arguments.process_limit,
        idle_timeout_seconds=arguments.idle_timeout_seconds,
        parent_pid=arguments.parent_pid,
        startup_progress_path=startup_progress_path or None,
    )
    return 0


def _public_record(record: JsonObject) -> JsonObject:
    result: JsonObject = {
        "processId": cast(JsonValue, record["processId"]),
        "command": cast(JsonValue, record["command"]),
        "status": cast(JsonValue, record["status"]),
        "exitCode": cast(JsonValue, record["exitCode"]),
        "outputPath": None,
    }
    # A record that a version 2 server wrote has no start time.
    if isinstance(started_at := record.get("startedAtUnixMs"), int):
        result["startedAtUnixMs"] = started_at
    return result


def _record_owner(record: JsonObject) -> ProcessOwner:
    # A record that a version 2 server wrote has no owner: only the model started processes.
    return "mcp_host" if record.get("owner") == "mcp_host" else "model"


def _start_intent_process_ids(payload: JsonObject) -> list[str]:
    raw_process_ids = payload.get("startIntentProcessIds")
    if raw_process_ids is None:
        return []
    if not isinstance(raw_process_ids, list) or not all(
        isinstance(process_id, str) and process_id for process_id in raw_process_ids
    ):
        raise ProcessProtocolError(
            "invalid_request",
            "startIntentProcessIds must be an array of non-empty strings",
        )
    process_ids = cast(list[str], raw_process_ids)
    if len(set(process_ids)) != len(process_ids):
        raise ProcessProtocolError(
            "invalid_request",
            "startIntentProcessIds must not contain duplicates",
        )
    return process_ids


def _write_bytes(payload: JsonObject, backend: ProcessBackend) -> bytes:
    variants = [key for key in ("text", "control", "bytesBase64") if key in payload]
    if len(variants) != 1:
        raise ProcessProtocolError(
            "invalid_request",
            "process_write requires exactly one of text, control, or bytesBase64",
        )
    if variants[0] == "text":
        return require_str(payload, "text", allow_empty=True).encode("utf-8")
    if variants[0] == "bytesBase64":
        try:
            value = base64.b64decode(require_str(payload, "bytesBase64"), validate=True)
        except (ValueError, binascii.Error) as error:
            raise ProcessProtocolError(
                "invalid_request", "bytesBase64 must be valid base64"
            ) from error
        if not value:
            raise ProcessProtocolError(
                "invalid_request", "bytesBase64 must decode to at least one byte"
            )
        return value
    raw_controls = payload.get("control")
    if (
        not isinstance(raw_controls, list)
        or not raw_controls
        or not all(isinstance(control, str) for control in raw_controls)
    ):
        raise ProcessProtocolError("invalid_request", "control must be a non-empty string array")
    try:
        return backend.encode_controls(cast(list[str], raw_controls))
    except ValueError as error:
        raise ProcessProtocolError("invalid_request", str(error)) from error


def _string_mapping(value: object, name: str) -> dict[str, str]:
    if not isinstance(value, dict) or not all(
        isinstance(key, str) and isinstance(item, str) for key, item in value.items()
    ):
        raise ProcessProtocolError("invalid_request", f"{name} must map strings to strings")
    result = cast(dict[str, str], value)
    if any(not key or "=" in key or "\0" in key or "\0" in item for key, item in result.items()):
        raise ProcessProtocolError(
            "invalid_request",
            f"{name} contains an invalid environment variable name or value",
        )
    return result


def _validate_subprocess_text(
    command: str, cwd: str, env: dict[str, str], base_env: dict[str, str] | None = None
) -> None:
    try:
        command.encode("utf-8")
        cwd.encode("utf-8")
        for mapping in (env,) if base_env is None else (env, base_env):
            for key, value in mapping.items():
                key.encode("utf-8")
                value.encode("utf-8")
    except UnicodeEncodeError:
        raise ProcessProtocolError(
            "invalid_request",
            "command, cwd, env, and baseEnv must contain valid Unicode",
        ) from None


def _group_ended(handle: ProcessHandle) -> bool:
    """Whether a handle whose stop failed has no process left in its group."""
    try:
        return not handle.group_is_alive()
    except OSError:
        return False


def _whole_characters(page: bytes, *, skip_partial_start: bool, keep_end: bool) -> slice:
    """Return the part of an output page that does not cut a UTF-8 character in two.

    Each page is decoded alone, so a cut character would become U+FFFD. The part keeps at
    least one byte, so that a reader always makes progress. Invalid UTF-8 stays in the part,
    and the decoder replaces it.
    """
    start = 0
    if skip_partial_start:
        while start < min(len(page), _MAX_UTF8_CONTINUATION_BYTES) and _is_continuation(
            page[start]
        ):
            start += 1
    end = len(page)
    if not keep_end:
        lead = end - 1
        while lead > start and end - lead <= _MAX_UTF8_CONTINUATION_BYTES:
            if not _is_continuation(page[lead]):
                break
            lead -= 1
        if lead >= start and end - lead < _utf8_character_length(page[lead]):
            end = lead
    if start >= end:
        return slice(0, len(page))
    return slice(start, end)


_MAX_UTF8_CONTINUATION_BYTES = 3


def _is_continuation(byte: int) -> bool:
    return byte & 0xC0 == 0x80


def _utf8_character_length(lead: int) -> int:
    if 0xC2 <= lead <= 0xDF:
        return 2
    if 0xE0 <= lead <= 0xEF:
        return 3
    if 0xF0 <= lead <= 0xF4:
        return 4
    # ASCII and invalid lead bytes are one byte: the decoder replaces an invalid byte.
    return 1


def _receipt_result(receipt: JsonObject) -> JsonObject:
    raw_error = receipt.get("error")
    if raw_error is None:
        return receipt
    error = require_object(raw_error, "operation error receipt")
    details = require_object(error.get("details", {}), "operation error receipt details")
    raise ProcessProtocolError(
        require_str(error, "code"),
        require_str(error, "message"),
        details=details,
    )


def _remove_own_endpoint(path: Path, start_nonce: str) -> None:
    try:
        endpoint = read_json(path)
        if endpoint.get("startNonce") == start_nonce:
            path.unlink(missing_ok=True)
    except (OSError, ProcessProtocolError):
        pass


if __name__ == "__main__":
    raise SystemExit(main())

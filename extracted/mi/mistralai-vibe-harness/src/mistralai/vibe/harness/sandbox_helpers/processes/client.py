"""Client and concurrency-safe startup for the Session process server."""

import contextlib
import errno
import math
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Protocol, cast

from ..process_tree import PROCESS_SERVER_PARENT_ENV
from .backend import ProcessBackend, helper_python_command

if os.name == "nt":
    from .windows import WindowsProcessBackend, start_under_parent

    _PROCESS_BACKEND: ProcessBackend = WindowsProcessBackend()
else:
    from .posix import PosixProcessBackend

    _PROCESS_BACKEND = PosixProcessBackend()

from .protocol import (
    MAX_FRAME_BYTES,
    PROCESS_CLIENT_CONNECT_TIMEOUT_SECONDS,
    PROCESS_CLIENT_RESPONSE_TIMEOUT_SECONDS,
    PROCESS_CLIENT_STARTUP_TIMEOUT_SECONDS,
    PROCESS_SERVER_MARKER,
    PROCESS_SERVER_STARTUP_PROGRESS_ENV,
    PROCESS_SERVER_TOKEN_ENV,
    PROTOCOL_VERSION,
    BackgroundProcessOperation,
    Endpoint,
    Handshake,
    JsonObject,
    JsonValue,
    ProcessProtocolError,
    decode_frame,
    encode_frame,
    operation_for_server,
    process_lifecycle_lock_timeout_seconds,
    process_shutdown_response_timeout_seconds,
    process_stop_response_timeout_seconds,
    require_object,
    require_str,
    speaks_protocol_version,
)
from .store import ProcessStore, read_json, resolve_state_directory

# The directory that holds this helper's `mistralai` package: in a sandbox, where the host
# installed the helper.
_PACKAGE_ROOT = Path(__file__).absolute().parents[__name__.count(".")]
_STARTUP_PROGRESS_PREFIX = ".startup-progress-"
_startup_cancel_event: ContextVar[threading.Event | None] = ContextVar(
    "_startup_cancel_event", default=None
)


@contextmanager
def cancel_startup_on(event: threading.Event) -> Iterator[None]:
    """Abort startup waits on this thread once ``event`` is set."""
    token = _startup_cancel_event.set(event)
    try:
        yield
    finally:
        _startup_cancel_event.reset(token)


def _read_progress(path: Path | str) -> int | None:
    try:
        return int(Path(path).read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        return None


class _StartupProgressTracker:
    def __init__(self, state_directory: Path) -> None:
        self.path = state_directory / f"{_STARTUP_PROGRESS_PREFIX}{secrets.token_hex(8)}"
        self._last = 0

    def advanced(self) -> bool:
        completed = _read_progress(self.path)
        if completed is not None and completed > self._last:
            self._last = completed
            return True
        return False

    def cleanup(self) -> None:
        for path in (self.path, self.path.with_name(f"{self.path.name}.tmp")):
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)


class _DirectoryProgressTracker:
    def __init__(self, state_directory: Path) -> None:
        self._state_directory = state_directory
        self._seen: dict[str, int] | None = None
        self._next_scan = 0.0

    def advanced(self, now: float, *, force: bool = False) -> bool:
        if not force and now < self._next_scan:
            return False
        self._next_scan = now + 0.25
        try:
            with os.scandir(self._state_directory) as entries:
                seen = {
                    entry.name: completed
                    for entry in entries
                    if entry.name.startswith(_STARTUP_PROGRESS_PREFIX)
                    and not entry.name.endswith(".tmp")
                    and (completed := _read_progress(entry.path)) is not None
                }
        except OSError:
            return False
        if self._seen is None:
            self._seen = seen
            return False
        advanced = {k: v for k, v in seen.items() if v > self._seen.get(k, 0)}
        self._seen.update(advanced)
        return bool(advanced)


class _ServerProcess(Protocol):
    """What the client reads of the process server it starts: a `Popen`, or on Windows, a
    process started as a child of the host's worker."""

    pid: int

    def poll(self) -> int | None: ...

    def wait(self, timeout: float | None = None) -> int: ...

    def terminate(self) -> None: ...

    def kill(self) -> None: ...


class ProcessServerError(ProcessProtocolError):
    """A typed failure returned by the process server."""


class _ConnectionRefusedDuringConnectError(ConnectionRefusedError):
    pass


class ProcessClient:
    """Connect to one Session server, starting it only when no live server exists."""

    def __init__(
        self,
        *,
        session_id: str,
        bundle_digest: str,
        state_root: str | Path | None = None,
        protocol_version: int = PROTOCOL_VERSION,
        startup_timeout_seconds: float = PROCESS_CLIENT_STARTUP_TIMEOUT_SECONDS,
        connect_timeout_seconds: float = PROCESS_CLIENT_CONNECT_TIMEOUT_SECONDS,
        response_timeout_seconds: float = PROCESS_CLIENT_RESPONSE_TIMEOUT_SECONDS,
        process_limit: int = 8,
        idle_timeout_seconds: float | None = None,
        exit_with_parent: bool = False,
    ) -> None:
        """`exit_with_parent` makes a server this client starts stop its processes and exit when
        this client's process ends: set it only where that process outlives every operation."""
        if process_limit < 1:
            raise ValueError("process_limit must be positive")
        if idle_timeout_seconds is not None and (
            not math.isfinite(idle_timeout_seconds) or idle_timeout_seconds <= 0
        ):
            raise ValueError("idle_timeout_seconds must be positive and finite")
        self.session_id = session_id
        self.bundle_digest = bundle_digest
        self.state_root = Path(state_root) if state_root is not None else None
        self.protocol_version = protocol_version
        self.startup_timeout_seconds = startup_timeout_seconds
        self.connect_timeout_seconds = connect_timeout_seconds
        self.response_timeout_seconds = response_timeout_seconds
        self.process_limit = process_limit
        self.idle_timeout_seconds = idle_timeout_seconds
        self.exit_with_parent = exit_with_parent
        self.state_directory = resolve_state_directory(session_id, state_root)
        self.endpoint_path = self.state_directory.path / "endpoint.json"
        self._startup_progress_path: Path | None = None

    def handshake(self) -> Handshake:
        result = self._send_after_ready(
            lambda _endpoint: {
                "type": "handshake",
                "sessionId": self.session_id,
                "protocolVersion": self.protocol_version,
            },
        )
        return Handshake.from_json(result)

    def request(self, operation: BackgroundProcessOperation, payload: JsonObject) -> JsonObject:
        result = self._send_after_ready(
            lambda endpoint: self._operation_frame(endpoint, operation, payload),
            response_timeout=self._operation_timeout(operation, payload),
        )
        return require_object(result, f"{operation} response")

    def _operation_frame(
        self,
        endpoint: Endpoint,
        operation: BackgroundProcessOperation,
        payload: JsonObject,
    ) -> JsonObject:
        protocol_version = self.protocol_version
        if protocol_version == PROTOCOL_VERSION:
            protocol_version, payload = operation_for_server(
                endpoint.protocol_version, operation, payload
            )
        return {
            "type": "operation",
            "sessionId": self.session_id,
            "protocolVersion": protocol_version,
            "operation": operation,
            "payload": payload,
        }

    def _send_after_ready(
        self,
        build_frame: Callable[[Endpoint], JsonObject],
        *,
        response_timeout: float | None = None,
    ) -> JsonValue:
        can_retry = True
        while True:
            endpoint = self._connect_or_start()
            request = {**build_frame(endpoint), "token": endpoint.token}
            try:
                return self._send(
                    endpoint,
                    request,
                    response_timeout=response_timeout,
                )
            except _ConnectionRefusedDuringConnectError:
                self._remove_endpoint_if_matches(endpoint)
                if not can_retry:
                    raise
                can_retry = False
            except (OSError, ProcessProtocolError) as error:
                if not can_retry or not self._is_server_exiting_error(endpoint, error):
                    raise
                can_retry = False

    def shutdown(self, start_nonce: str | None = None) -> JsonObject:
        with self._startup_lock():
            try:
                endpoint = self._read_endpoint()
            except ProcessProtocolError:
                if not self._remove_endpoint_if_server_unowned(None):
                    raise
                return self._shutdown_without_live_server(start_nonce)
            if endpoint is None:
                return self._wait_for_shutdown_exit(None, start_nonce)
            try:
                handshake = self._frozen_handshake_endpoint(endpoint)
                expected_nonce = start_nonce or handshake.start_nonce
                result = self._send(
                    endpoint,
                    {
                        "type": "shutdown",
                        "token": endpoint.token,
                        "sessionId": self.session_id,
                        "protocolVersion": self.protocol_version,
                        "startNonce": expected_nonce,
                    },
                    response_timeout=process_shutdown_response_timeout_seconds(
                        endpoint.process_limit,
                        self.response_timeout_seconds,
                    ),
                )
                response = require_object(result, "shutdown response")
            except _ConnectionRefusedDuringConnectError:
                self._remove_endpoint_if_matches(endpoint)
                return self._wait_for_shutdown_exit(endpoint, start_nonce)
            except (OSError, ProcessProtocolError) as error:
                if self._is_server_exiting_error(endpoint, error):
                    return self._wait_for_shutdown_exit(endpoint, start_nonce)
                if isinstance(error, (OSError, ProcessServerError)):
                    raise
                raise ProcessServerError(
                    "process_server_shutdown_unconfirmed",
                    "process server returned an invalid shutdown response",
                    details={"causeCode": error.code},
                ) from error
            deadline = time.monotonic() + self.startup_timeout_seconds
            while self.endpoint_path.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            return response

    def _check_startup_cancelled(self) -> None:
        cancel_event = _startup_cancel_event.get()
        if cancel_event is not None and cancel_event.is_set():
            raise ProcessServerError(
                "process_server_start_cancelled",
                "process server startup was cancelled",
            )

    def _wait_during_startup(self, seconds: float, *, cancellable: bool = True) -> None:
        if seconds <= 0:
            return
        cancel_event = _startup_cancel_event.get() if cancellable else None
        if cancel_event is not None:
            cancel_event.wait(seconds)
            return
        time.sleep(seconds)

    def _probe_existing_endpoint(
        self, *, unlink_invalid: bool = False
    ) -> tuple[Endpoint | None, bool]:
        try:
            endpoint = self._read_endpoint()
        except ProcessProtocolError:
            if unlink_invalid:
                self.endpoint_path.unlink(missing_ok=True)
            return None, False
        if endpoint is None:
            return None, False
        try:
            self._handshake_endpoint(endpoint)
        except (OSError, ProcessProtocolError) as error:
            if _is_incompatible_server(error):
                raise
            if not self._remove_endpoint_if_server_absent(endpoint, error):
                raise
            return endpoint, False
        self._check_startup_cancelled()
        return endpoint, True

    def _connect_or_start(self) -> Endpoint:
        self._check_startup_cancelled()
        endpoint, ready = self._probe_existing_endpoint()
        if ready and endpoint is not None:
            return endpoint

        with self._startup_lock(cancellable=True):
            self._check_startup_cancelled()
            endpoint, ready = self._probe_existing_endpoint(unlink_invalid=True)
            if ready and endpoint is not None:
                return endpoint
            if not self._wait_for_server_exit(endpoint, cancellable=True):
                raise ProcessServerError(
                    "process_server_shutting_down",
                    "previous process server did not finish shutting down",
                )
            self._check_startup_cancelled()
            progress = _StartupProgressTracker(self.state_directory.path)
            self._startup_progress_path = progress.path
            try:
                process = self._spawn_server()
                ready_endpoint: Endpoint | None = None
                try:
                    deadline = time.monotonic() + self.startup_timeout_seconds
                    last_error: OSError | ProcessProtocolError | None = None
                    while True:
                        self._check_startup_cancelled()
                        if progress.advanced():
                            deadline = time.monotonic() + self.startup_timeout_seconds
                        try:
                            endpoint = self._read_endpoint()
                        except ProcessProtocolError as error:
                            last_error = error
                            endpoint = None
                        if endpoint is not None:
                            try:
                                self._handshake_endpoint(endpoint)
                            except (OSError, ProcessProtocolError) as error:
                                if _is_incompatible_server(error):
                                    raise
                                last_error = error
                            else:
                                ready_endpoint = endpoint
                                break
                        if process.poll() is not None:
                            break
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            if progress.advanced():
                                deadline = time.monotonic() + self.startup_timeout_seconds
                                remaining = deadline - time.monotonic()
                            else:
                                break
                        self._wait_during_startup(min(0.02, remaining))
                    if ready_endpoint is None:
                        details: JsonObject = {"serverLog": self._server_log_tail()}
                        if last_error is not None:
                            details["lastError"] = str(last_error)
                        raise ProcessServerError(
                            "process_server_start_failed",
                            "process server did not become ready",
                            details=details,
                        )
                except BaseException:
                    self._terminate_startup_candidate(process)
                    self._remove_candidate_endpoint(process.pid)
                    raise
                self._check_startup_cancelled()
                return ready_endpoint
            finally:
                self._startup_progress_path = None
                progress.cleanup()

    @contextmanager
    def _startup_lock(self, *, cancellable: bool = False) -> Iterator[None]:
        if cancellable:
            self._check_startup_cancelled()
        try:
            endpoint_hint = self._read_endpoint()
        except ProcessProtocolError:
            endpoint_hint = None
        process_limit = self.process_limit
        if endpoint_hint is not None:
            process_limit = max(process_limit, endpoint_hint.process_limit)

        startup_lock = self.state_directory.path / "startup.lock"
        descriptor = os.open(startup_lock, os.O_RDWR | os.O_CREAT, 0o600)
        timeout_seconds = process_lifecycle_lock_timeout_seconds(
            process_limit,
            self.connect_timeout_seconds,
            self.response_timeout_seconds,
            self.startup_timeout_seconds,
        )
        deadline = time.monotonic() + timeout_seconds
        progress: _DirectoryProgressTracker | None = None
        try:
            while True:
                if cancellable:
                    self._check_startup_cancelled()
                try:
                    _PROCESS_BACKEND.lock_file(descriptor, blocking=False)
                    break
                except BlockingIOError as error:
                    now = time.monotonic()
                    remaining = deadline - now
                    if cancellable:
                        if progress is None:
                            progress = _DirectoryProgressTracker(self.state_directory.path)
                        if progress.advanced(now, force=remaining <= 0):
                            deadline = max(deadline, now + self.startup_timeout_seconds)
                            remaining = deadline - now
                    if remaining <= 0:
                        raise ProcessServerError(
                            "process_server_startup_lock_timeout",
                            "timed out waiting for the process-server startup lock",
                            details={"timeoutSeconds": timeout_seconds},
                        ) from error
                    self._wait_during_startup(min(0.01, remaining), cancellable=cancellable)
            yield
        finally:
            os.close(descriptor)

    def _shutdown_without_live_server(self, start_nonce: str | None) -> JsonObject:
        store = ProcessStore(self.state_directory.path, self.session_id)
        confirmed_nonce = store.confirmed_shutdown_nonce
        if start_nonce is not None and start_nonce != confirmed_nonce:
            confirmed_nonce = None
        if confirmed_nonce is None:
            store.recover()
        return {"shutdown": True, "startNonce": confirmed_nonce or ""}

    def _remove_endpoint_if_matches(self, endpoint: Endpoint) -> None:
        try:
            current_endpoint = self._read_endpoint()
        except ProcessProtocolError:
            return
        if current_endpoint == endpoint:
            self.endpoint_path.unlink(missing_ok=True)

    def _remove_endpoint_if_server_absent(
        self,
        endpoint: Endpoint,
        error: OSError | ProcessProtocolError,
    ) -> bool:
        if self._is_server_exiting_error(endpoint, error):
            return True
        if isinstance(error, _ConnectionRefusedDuringConnectError):
            self._remove_endpoint_if_matches(endpoint)
            return True

        return self._remove_endpoint_if_server_unowned(endpoint)

    def _is_server_exiting_error(self, endpoint: Endpoint, error: BaseException) -> bool:
        if isinstance(error, ProcessProtocolError) and error.code == "process_server_shutting_down":
            return True
        is_disconnect = isinstance(error, (ConnectionResetError, BrokenPipeError)) or (
            isinstance(error, ProcessProtocolError)
            and not isinstance(error, ProcessServerError)
            and error.code == "invalid_process_server_response"
        )
        if not is_disconnect:
            return False
        try:
            return self._read_endpoint() != endpoint
        except ProcessProtocolError:
            return True

    def _wait_for_shutdown_exit(
        self, endpoint: Endpoint | None, start_nonce: str | None
    ) -> JsonObject:
        if not self._wait_for_server_exit(endpoint):
            raise ProcessServerError(
                "process_server_shutdown_unconfirmed", "process server did not finish shutting down"
            )
        return self._shutdown_without_live_server(start_nonce)

    def _wait_for_server_exit(
        self,
        endpoint: Endpoint | None,
        *,
        cancellable: bool = False,
    ) -> bool:
        deadline = time.monotonic() + self.startup_timeout_seconds
        while True:
            if cancellable:
                self._check_startup_cancelled()
            if self._remove_endpoint_if_server_unowned(endpoint):
                return True
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return False
            self._wait_during_startup(min(0.01, remaining), cancellable=cancellable)

    def _remove_endpoint_if_server_unowned(self, endpoint: Endpoint | None) -> bool:
        lifetime_lock = self.state_directory.path / "server.lock"
        try:
            descriptor = os.open(lifetime_lock, os.O_RDWR | os.O_CREAT, 0o600)
        except OSError:
            return False
        try:
            try:
                _PROCESS_BACKEND.lock_file(descriptor, blocking=False)
            except OSError:
                return False
            if endpoint is None:
                self.endpoint_path.unlink(missing_ok=True)
            else:
                self._remove_endpoint_if_matches(endpoint)
            return True
        finally:
            os.close(descriptor)

    def _spawn_server(self) -> _ServerProcess:
        token = secrets.token_urlsafe(32)
        server_arguments = [
            PROCESS_SERVER_MARKER,
            "--session-id",
            self.session_id,
            "--bundle-digest",
            self.bundle_digest,
            "--process-limit",
            str(self.process_limit),
        ]
        if self.state_root is not None:
            server_arguments.extend(("--state-root", str(self.state_root)))
        if self.idle_timeout_seconds is not None:
            server_arguments.extend(("--idle-timeout-seconds", str(self.idle_timeout_seconds)))
        if self.exit_with_parent:
            server_arguments.extend(("--parent-pid", str(os.getpid())))
        # Insert `_PACKAGE_ROOT` after stdlib and before site-packages so `-I` finds this
        # helper copy without shadowing stdlib.
        bootstrap = (
            "import site, sys\n"
            f"root = {str(_PACKAGE_ROOT)!r}\n"
            "if root not in sys.path:\n"
            "    sites = set(site.getsitepackages())\n"
            "    at = next((i for i, p in enumerate(sys.path) if p in sites), len(sys.path))\n"
            "    sys.path.insert(at, root)\n"
            "from mistralai.vibe.harness.sandbox_helpers.processes import server\n"
            "raise SystemExit(server.main())"
        )
        command = (
            [sys.executable, *server_arguments]
            if getattr(sys, "frozen", False)
            else helper_python_command("-c", bootstrap, *server_arguments)
        )
        environment = os.environ.copy()
        environment[PROCESS_SERVER_TOKEN_ENV] = token
        if self._startup_progress_path is not None:
            environment[PROCESS_SERVER_STARTUP_PROGRESS_ENV] = str(self._startup_progress_path)
        else:
            environment.pop(PROCESS_SERVER_STARTUP_PROGRESS_ENV, None)
        # The worker named here is this command's: the server's processes must not inherit it.
        parent = environment.pop(PROCESS_SERVER_PARENT_ENV, None)
        log_path = self.state_directory.path / "server.log"
        descriptor = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        creation_flags = 0
        if os.name == "nt":
            creation_flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(
                subprocess, "DETACHED_PROCESS", 0
            )
        try:
            if os.name == "nt" and parent is not None:
                try:
                    return start_under_parent(
                        int(parent), command, env=environment, output_descriptor=descriptor
                    )
                except (OSError, ValueError) as error:
                    # Started below instead, the server stays in the job of the command that
                    # starts it, and a stop of that command ends it.
                    os.write(
                        descriptor,
                        f"could not start the process server under process {parent} "
                        f"({error!r}); starting it in the command's job\n".encode(),
                    )
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=descriptor,
                stderr=subprocess.STDOUT,
                env=environment,
                close_fds=True,
                start_new_session=os.name != "nt",
                creationflags=creation_flags,
            )
        finally:
            os.close(descriptor)
        return process

    def _handshake_endpoint(self, endpoint: Endpoint) -> Handshake:
        handshake = self._frozen_handshake_endpoint(endpoint)
        # The client talks to a server of any version it speaks, so their limits must match.
        speaks_server_version = handshake.protocol_version == self.protocol_version or (
            self.protocol_version == PROTOCOL_VERSION
            and speaks_protocol_version(handshake.protocol_version)
        )
        if speaks_server_version and endpoint.process_limit != self.process_limit:
            raise ProcessServerError(
                "incompatible_process_server",
                "running process server uses a different process limit",
                details={
                    "clientProcessLimit": self.process_limit,
                    "serverProcessLimit": endpoint.process_limit,
                    "startNonce": handshake.start_nonce,
                },
            )
        return handshake

    def _frozen_handshake_endpoint(self, endpoint: Endpoint) -> Handshake:
        result = self._send(
            endpoint,
            {
                "type": "handshake",
                "token": endpoint.token,
                "sessionId": self.session_id,
                "protocolVersion": self.protocol_version,
            },
        )
        return Handshake.from_json(result)

    def _send(
        self,
        endpoint: Endpoint,
        frame: JsonObject,
        *,
        response_timeout: float | None = None,
    ) -> JsonValue:
        try:
            connection = socket.create_connection(
                (endpoint.host, endpoint.port),
                timeout=self.connect_timeout_seconds,
            )
        except TimeoutError as error:
            raise ProcessServerError(
                "process_server_connect_timeout",
                "timed out connecting to the process server",
            ) from error
        except OSError as error:
            if isinstance(error, ConnectionRefusedError) or error.errno == errno.ECONNREFUSED:
                raise _ConnectionRefusedDuringConnectError(error.errno, str(error)) from error
            raise
        with connection:
            connection.settimeout(response_timeout or self.response_timeout_seconds)
            connection.sendall(encode_frame(frame))
            response_file = connection.makefile("rb")
            try:
                raw = response_file.readline(MAX_FRAME_BYTES + 2)
            except TimeoutError as error:
                raise ProcessServerError(
                    "process_server_response_timeout",
                    "timed out waiting for the process server",
                ) from error
        if not raw or not raw.endswith(b"\n") or len(raw) > MAX_FRAME_BYTES + 1:
            raise ProcessProtocolError(
                "invalid_process_server_response",
                "process-server response is missing or exceeds the frame limit",
            )
        response = decode_frame(raw[:-1])
        if response.get("ok") is True:
            return cast(JsonValue, response.get("result"))
        error = require_object(response.get("error"), "process-server error")
        details_value = error.get("details")
        details = cast(JsonObject, details_value) if isinstance(details_value, dict) else {}
        raise ProcessServerError(
            require_str(error, "code"),
            require_str(error, "message"),
            details=details,
        )

    def _read_endpoint(self) -> Endpoint | None:
        try:
            return Endpoint.from_json(read_json(self.endpoint_path))
        except FileNotFoundError:
            return None
        except ProcessProtocolError as error:
            if not self.endpoint_path.exists():
                return None
            raise error

    def _server_log_tail(self) -> str:
        try:
            return (self.state_directory.path / "server.log").read_text(
                encoding="utf-8", errors="replace"
            )[-4_000:]
        except OSError:
            return ""

    def _operation_timeout(
        self,
        operation: BackgroundProcessOperation,
        payload: JsonObject,
    ) -> float:
        if operation in {"process_output", "process_wait"}:
            wait_ms = payload.get("waitMs", 0)
            if isinstance(wait_ms, int) and not isinstance(wait_ms, bool):
                return max(self.response_timeout_seconds, wait_ms / 1000 + 1)
        if operation == "process_stop":
            return process_stop_response_timeout_seconds(self.response_timeout_seconds)
        return self.response_timeout_seconds

    def _terminate_startup_candidate(self, process: _ServerProcess) -> None:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=1)

    def _remove_candidate_endpoint(self, process_id: int) -> None:
        try:
            endpoint = self._read_endpoint()
        except ProcessProtocolError:
            self.endpoint_path.unlink(missing_ok=True)
            return
        if endpoint is not None and endpoint.server_pid == process_id:
            self.endpoint_path.unlink(missing_ok=True)


def _is_incompatible_server(error: BaseException) -> bool:
    return isinstance(error, ProcessProtocolError) and error.code == "incompatible_process_server"

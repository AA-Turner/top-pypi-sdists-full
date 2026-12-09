"""Host transport layer for persistent CLI processes.

Contains synchronous and asynchronous transports that communicate over
newline-delimited JSON-RPC.

Process lifecycle, stdin/stdout I/O, pending request tracking, and timeouts live here.
Protocol encoding/decoding and error mapping are delegated to protocol.py.
"""

from __future__ import annotations

import asyncio
import enum
import logging
import os
import subprocess
import threading
import time
from typing import Any, Dict, List, Optional


from .errors import (
    HOST_DISCONNECTED,
    HOST_HANDSHAKE_FAILED,
    HOST_PROTOCOL_ERROR,
    HOST_QUEUE_FULL,
    HOST_SHUTDOWN_FAILED,
    HOST_TIMEOUT,
    SuperDocError,
)
from .protocol import (
    ChangeMode,
    InvalidFrame,
    JsonRpcError,
    JsonRpcNotification,
    JsonRpcResponse,
    build_cli_invoke_payload,
    build_structured_read_input,
    build_operation_argv,
    encode_jsonrpc_request,
    map_jsonrpc_error,
    parse_jsonrpc_line,
    resolve_invocation,
    resolve_watchdog_timeout,
    validate_capabilities,
    COLLABORATION_AUTH_PER_OPEN_FEATURE,
    IDENTITY_CLAIM_PER_OPEN_FEATURE,
    normalize_collaboration_auth,
    normalize_identity_claim,
)
from .notifications import (
    DEFAULT_NOTIFICATION_CAPACITY,
    AsyncNotifications,
    NotificationHub,
    Notifications,
)
from .sdk_policy import SDK_POLICY

logger = logging.getLogger('superdoc.transport')


# Default stdout StreamReader buffer for the async transport. Host responses
# are single newline-delimited JSON lines, so this caps the largest individual
# response a caller can receive. Raise it if your workload routinely produces
# responses above this size (e.g. whole-document reads on very large docs).
DEFAULT_STDOUT_BUFFER_LIMIT_BYTES = 64 * 1024 * 1024
DEFAULT_WATCHDOG_TIMEOUT_MS = 35_000

def _host_state_directory(env: Dict[str, str]) -> Optional[str]:
    # Match the CLI's getStateRoot using the child environment and spawn directory.
    try:
        override = env.get('SUPERDOC_CLI_STATE_DIR')
        if override:
            return os.path.abspath(override)
        home = env.get('USERPROFILE' if os.name == 'nt' else 'HOME')
        if not home and os.name == 'posix':
            import pwd

            home = pwd.getpwuid(os.geteuid()).pw_dir
        if home:
            return os.path.abspath(os.path.join(home, '.superdoc-cli', 'state', 'v1'))
    except (OSError, KeyError):
        pass
    return None


def _check_shutdown(returncode: Optional[int], timed_out: bool, state_directory: Optional[str]) -> None:
    if returncode == 0 and not timed_out:
        return
    message = 'Host shutdown failed.'
    details: Dict[str, Any] = {'returncode': returncode, 'timed_out': timed_out}
    if state_directory is not None:
        message += f' Check the working documents in {state_directory}.'
        details['path'] = state_directory
    raise SuperDocError(message, code=HOST_SHUTDOWN_FAILED, details=details)


# Opt-in debug logging via SUPERDOC_DEBUG=1 or SUPERDOC_LOG_LEVEL=debug.
# Only configures the named logger — never mutates root logging config.
_log_level = os.environ.get('SUPERDOC_LOG_LEVEL', '').lower()
if os.environ.get('SUPERDOC_DEBUG') == '1' or _log_level == 'debug':
    logger.setLevel(logging.DEBUG)
    if not logger.handlers:
        _handler = logging.StreamHandler()
        _handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s: %(message)s'))
        logger.addHandler(_handler)


def _capture_revision_provenance(params):
    if not any(name in params for name in ('author', 'date', 'revisionId')):
        return params
    captured = dict(params)
    author = params.get('author')
    if isinstance(author, dict):
        captured['author'] = dict(author)
    return captured


class _State(enum.Enum):
    DISCONNECTED = 'DISCONNECTED'
    CONNECTING = 'CONNECTING'
    CONNECTED = 'CONNECTED'
    DISPOSING = 'DISPOSING'


_HOST_HEAP_SIZE = SDK_POLICY['hostHeapSize']
_BYTES_PER_MB = 1024 * 1024


def validate_host_heap_size_mb(host_heap_size_mb: Optional[int]) -> None:
    if host_heap_size_mb is None:
        return
    minimum, maximum = _HOST_HEAP_SIZE['minMb'], _HOST_HEAP_SIZE['maxMb']
    if (
        isinstance(host_heap_size_mb, bool)
        or not isinstance(host_heap_size_mb, int)
        or not minimum <= host_heap_size_mb <= maximum
    ):
        raise SuperDocError(
            f'host_heap_size_mb must be an integer from {minimum} to {maximum}.',
            code='INVALID_ARGUMENT',
            details={'hostHeapSizeMb': host_heap_size_mb},
        )


def _names_variable(key: str, name: str, windows: bool) -> bool:
    return key.upper() == name.upper() if windows else key == name


def _variable_value(source: Dict[str, str], name: str, windows: bool) -> Optional[str]:
    return next((value for key, value in source.items() if _names_variable(key, name, windows)), None)


def build_host_environment(
    inherited: Dict[str, str],
    client_env: Dict[str, str],
    host_heap_size_mb: Optional[int],
    windows: bool = os.name == 'nt',
) -> Dict[str, str]:
    env = {**inherited, **client_env}
    if host_heap_size_mb is None:
        return env
    variable = _HOST_HEAP_SIZE['environmentVariable']
    value = _variable_value(client_env, variable, windows)
    if value is None:
        value = _variable_value(inherited, variable, windows)
    if value is None:
        value = str(host_heap_size_mb * _BYTES_PER_MB)
    env = {key: item for key, item in env.items() if not _names_variable(key, variable, windows)}
    env[variable] = value
    return env


def _validate_per_open_options(
    operation_id: Any,
    collaboration_auth: Optional[Dict[str, str]],
    identity_claim: Optional[str],
) -> tuple:
    normalized_collaboration_auth = (
        normalize_collaboration_auth(collaboration_auth)
        if collaboration_auth is not None
        else None
    )
    if normalized_collaboration_auth is not None and operation_id != 'doc.open':
        raise SuperDocError(
            'collaboration_auth is supported only for doc.open requests.',
            code='INVALID_ARGUMENT',
        )
    normalized_identity_claim = (
        normalize_identity_claim(identity_claim) if identity_claim is not None else None
    )
    if normalized_identity_claim is not None and operation_id != 'doc.open':
        raise SuperDocError(
            'identity_claim is supported only for doc.open requests.',
            code='INVALID_ARGUMENT',
        )
    return normalized_collaboration_auth, normalized_identity_claim


def _require_per_open_features(
    host_features: set,
    collaboration_auth: Optional[Dict[str, str]],
    identity_claim: Optional[str],
) -> None:
    if collaboration_auth is not None and COLLABORATION_AUTH_PER_OPEN_FEATURE not in host_features:
        raise SuperDocError(
            'The connected CLI host does not support per-open collaboration authentication.',
            code='CAPABILITY_UNSUPPORTED',
            details={'feature': COLLABORATION_AUTH_PER_OPEN_FEATURE},
        )
    if identity_claim is not None and (
        IDENTITY_CLAIM_PER_OPEN_FEATURE is None or IDENTITY_CLAIM_PER_OPEN_FEATURE not in host_features
    ):
        raise SuperDocError(
            'The connected CLI host does not support a per-open identity claim.',
            code='CAPABILITY_UNSUPPORTED',
            details={'feature': IDENTITY_CLAIM_PER_OPEN_FEATURE},
        )


class _ResponseTimeout(Exception):
    pass


class _SyncReader:
    def __init__(self, process: subprocess.Popen, hub: NotificationHub, on_eof) -> None:
        self._process = process
        self._hub = hub
        self._on_eof = on_eof
        self._condition = threading.Condition()
        self._responses: Dict[int, Any] = {}
        self._eof = False
        self._disconnect_reported = False
        self._thread = threading.Thread(target=self._run, name='superdoc-host-reader', daemon=True)
        self._thread.start()

    def _run(self) -> None:
        stdout = self._process.stdout
        try:
            while stdout is not None:
                raw = stdout.readline()
                if not raw:
                    break
                msg = parse_jsonrpc_line(raw.decode('utf-8', errors='replace'))
                if isinstance(msg, JsonRpcNotification):
                    logger.debug('Notification received: method=%s', msg.method)
                    self._hub.publish(msg)
                    continue
                if isinstance(msg, InvalidFrame):
                    continue
                with self._condition:
                    self._responses[msg.id] = msg
                    self._condition.notify_all()
        except Exception as exc:
            logger.debug('Reader thread error: %s', exc)
        finally:
            with self._condition:
                self._eof = True
                self._condition.notify_all()
            self._on_eof(self)

    def wait_for(self, request_id: int, deadline: float) -> Any:
        with self._condition:
            while True:
                msg = self._responses.pop(request_id, None)
                if msg is not None:
                    for stale in [key for key in self._responses if key < request_id]:
                        del self._responses[stale]
                    return msg
                if self._eof:
                    return None
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise _ResponseTimeout()
                self._condition.wait(remaining)

    def join(self, timeout: float) -> None:
        if self._thread is not threading.current_thread():
            self._thread.join(timeout)

    def report_disconnect(self, error: SuperDocError) -> None:
        with self._condition:
            if self._disconnect_reported:
                return
            self._disconnect_reported = True
        self._hub.disconnect(error)


# ---------------------------------------------------------------------------
# SyncHostTransport
# ---------------------------------------------------------------------------

class SyncHostTransport:
    """Synchronous blocking host transport.

    Writes one JSON-RPC request to stdin; a background reader thread delivers
    the matching response ID, publishes notifications to subscribers and skips
    invalid frames. A watchdog deadline kills a host that does not respond.

    Thread-safety: a threading.Lock serializes concurrent invoke() calls.
    """

    def __init__(
        self,
        cli_bin: str,
        *,
        env: Optional[Dict[str, str]] = None,
        startup_timeout_ms: int = 5_000,
        shutdown_timeout_ms: Optional[int] = None,
        request_timeout_ms: Optional[int] = None,
        watchdog_timeout_ms: int = DEFAULT_WATCHDOG_TIMEOUT_MS,
        default_change_mode: Optional[ChangeMode] = None,
        user: Optional[Dict[str, str]] = None,
        host_heap_size_mb: Optional[int] = None,
    ) -> None:
        validate_host_heap_size_mb(host_heap_size_mb)
        self._host_heap_size_mb = host_heap_size_mb
        self._cli_bin = cli_bin
        self._env = env or {}
        self._startup_timeout_ms = startup_timeout_ms
        self._shutdown_timeout_ms = shutdown_timeout_ms if shutdown_timeout_ms is not None else resolve_watchdog_timeout(
            max(DEFAULT_WATCHDOG_TIMEOUT_MS, watchdog_timeout_ms), request_timeout_ms=request_timeout_ms,
        )
        self._request_timeout_ms = request_timeout_ms
        self._watchdog_timeout_ms = watchdog_timeout_ms
        self._default_change_mode = default_change_mode
        self._user = user

        self._process: Optional[subprocess.Popen] = None
        self._state = _State.DISCONNECTED
        self._next_request_id = 1
        self._host_features: set[str] = set()
        self._lock = threading.Lock()
        self._reader: Optional[_SyncReader] = None
        self._notifications = NotificationHub()

    # -- Lifecycle -----------------------------------------------------------

    def connect(self) -> None:
        """Ensure the host process is running and handshake is complete."""
        with self._lock:
            self._ensure_connected()

    def subscribe(self, capacity: int = DEFAULT_NOTIFICATION_CAPACITY) -> Notifications:
        return self._notifications.subscribe_sync(capacity)

    def dispose(self) -> None:
        """Gracefully shut down the host process. Every subscription ends, even when shutdown fails."""
        with self._lock:
            try:
                self._shutdown_locked()
            finally:
                self._notifications.close()

    def _shutdown_locked(self) -> None:
        if self._state == _State.DISCONNECTED or self._state == _State.DISPOSING:
            return
        self._state = _State.DISPOSING

        process = self._process
        if process is None:
            self._state = _State.DISCONNECTED
            return

        if process.poll() is not None:
            self._cleanup()
            _check_shutdown(process.returncode, False, self._state_directory)
            return

        # The host acknowledges the request before checkpointing its sessions.
        try:
            self._write_request('host.shutdown', {})
        except Exception:
            pass

        timed_out = False
        try:
            process.wait(timeout=self._shutdown_timeout_ms / 1000)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        finally:
            self._cleanup()
        _check_shutdown(process.returncode, timed_out, self._state_directory)

    @property
    def state(self) -> str:
        return self._state.value

    # -- Invocation ----------------------------------------------------------

    def invoke(
        self,
        operation: Dict[str, Any],
        params: Dict[str, Any],
        *,
        timeout_ms: Optional[int] = None,
        stdin_bytes: Optional[bytes] = None,
        collaboration_auth: Optional[Dict[str, str]] = None,
        identity_claim: Optional[str] = None,
    ) -> Any:
        """Invoke an SDK operation over the selected host transport."""
        params = _capture_revision_provenance(params)
        with self._lock:
            if self._state == _State.DISPOSING:
                raise SuperDocError(
                    'Host is disposing.',
                    code=HOST_DISCONNECTED,
                )
            operation_id = operation.get('operationId')
            normalized_collaboration_auth, normalized_identity_claim = _validate_per_open_options(
                operation_id, collaboration_auth, identity_claim,
            )
            self._ensure_connected()
            _require_per_open_features(
                self._host_features, normalized_collaboration_auth, normalized_identity_claim,
            )


            watchdog = resolve_watchdog_timeout(
                self._watchdog_timeout_ms, timeout_ms, self._request_timeout_ms,
            )
            argv = build_operation_argv(
                operation, params,
                timeout_ms=timeout_ms,
                default_change_mode=self._default_change_mode,
                user=self._user,
            )
            payload = build_cli_invoke_payload(
                argv, stdin_bytes, normalized_collaboration_auth, normalized_identity_claim,
            )
            structured = (
                build_structured_read_input(
                    operation, params, stdin_bytes, normalized_collaboration_auth, encoded_argv=argv,
                )
                if 'cli.invoke.structuredReads' in self._host_features
                and normalized_identity_claim is None else None
            )
            if structured is not None:
                payload = {'operationId': operation_id, 'input': structured}
                if timeout_ms is not None:
                    payload['timeoutMs'] = timeout_ms
            result = self._send_request('cli.invoke', payload, watchdog)

            if not isinstance(result, dict):
                raise SuperDocError(
                    'Host returned invalid cli.invoke result.',
                    code=HOST_PROTOCOL_ERROR,
                    details={'result': result},
                )

            return result.get('data')

    # -- Internal ------------------------------------------------------------

    def _ensure_connected(self) -> None:
        """Spawn and handshake if not already connected. Must be called under lock."""
        if self._state == _State.CONNECTED and self._process and self._process.poll() is None:
            return
        if self._state == _State.CONNECTING:
            return
        self._start_host()

    def _start_host(self) -> None:
        """Spawn the host process and perform capability handshake."""
        self._state = _State.CONNECTING

        env = build_host_environment(dict(os.environ), self._env, self._host_heap_size_mb)
        self._state_directory = _host_state_directory(env)
        command, prefix_args = resolve_invocation(self._cli_bin)
        args = (
            [command, *prefix_args, 'host', '--stdio']
        )

        try:
            self._process = subprocess.Popen(
                args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env=env,
            )
            logger.debug('Host spawned (pid=%s, bin=%s).', self._process.pid, self._cli_bin)
        except Exception as exc:
            self._state = _State.DISCONNECTED
            raise SuperDocError(
                f'Failed to start host process: {exc}',
                code=HOST_HANDSHAKE_FAILED,
                details={'message': str(exc)},
            ) from exc

        self._reader = _SyncReader(self._process, self._notifications, self._on_reader_eof)

        # Handshake.
        try:
            capabilities = self._send_request(
                'host.capabilities', {}, self._startup_timeout_ms,
            )
            validate_capabilities(
                capabilities,
                tuple(SDK_POLICY['cliRequiredFeatures']),
            )
            self._host_features = set(capabilities['features'])
            logger.debug(
                'Handshake complete (version=%s, features=%s).',
                capabilities.get('protocolVersion') if isinstance(capabilities, dict) else '?',
                capabilities.get('features') if isinstance(capabilities, dict) else '?',
            )
        except SuperDocError:
            self._kill_and_reset()
            raise
        except Exception as exc:
            self._kill_and_reset()
            raise SuperDocError(
                'Host handshake failed.',
                code=HOST_HANDSHAKE_FAILED,
                details={'message': str(exc)},
            ) from exc

        self._state = _State.CONNECTED

    def _send_request(
        self,
        method: str,
        params: Any,
        watchdog_ms: int,
        *,
        request_timeout_ms: Optional[int] = None,
    ) -> Any:
        """Write a JSON-RPC request and block-read until matching response."""
        process = self._process
        if not process or not process.stdin or not process.stdout:
            raise SuperDocError('Host process is not available.', code=HOST_DISCONNECTED)

        request_id = self._next_request_id
        self._next_request_id += 1

        line = encode_jsonrpc_request(
            request_id, method, params, request_timeout_ms=request_timeout_ms,
        )
        logger.debug('Request #%d: method=%s', request_id, method)

        reader = self._reader
        if reader is None:
            raise SuperDocError('Host process is not available.', code=HOST_DISCONNECTED)
        deadline = time.monotonic() + watchdog_ms / 1000
        write_timed_out = threading.Event()

        def _kill_blocked_write() -> None:
            write_timed_out.set()
            try:
                process.kill()
            except Exception:
                pass

        write_watchdog = threading.Timer(watchdog_ms / 1000, _kill_blocked_write)
        write_watchdog.daemon = True
        write_watchdog.start()
        try:
            process.stdin.write(line.encode('utf-8'))
            process.stdin.flush()
        except Exception as exc:
            if write_timed_out.is_set():
                raise self._watchdog_timeout(reader, method, watchdog_ms) from exc
            self._kill_and_reset()
            raise SuperDocError(
                'Failed to write request to host process.',
                code=HOST_DISCONNECTED,
                details={'method': method},
            ) from exc
        finally:
            write_watchdog.cancel()

        try:
            msg = reader.wait_for(request_id, deadline)
        except _ResponseTimeout:
            raise self._watchdog_timeout(reader, method, watchdog_ms) from None

        if msg is None:
            try:
                exit_code = process.wait(timeout=1)
            except Exception:
                exit_code = process.poll()
            disconnect_error = SuperDocError(
                'Host process disconnected.',
                code=HOST_DISCONNECTED,
                details={'exit_code': exit_code, 'signal': None},
            )
            if self._state != _State.DISPOSING:
                reader.report_disconnect(disconnect_error)
            self._kill_and_reset()
            raise disconnect_error

        if isinstance(msg, JsonRpcError):
            logger.debug('Response #%d: error', request_id)
            raise map_jsonrpc_error(msg.error)

        logger.debug('Response #%d: ok', request_id)
        return msg.result

    def _watchdog_timeout(self, reader: _SyncReader, method: str, watchdog_ms: int) -> SuperDocError:
        if self._state != _State.DISPOSING:
            reader.report_disconnect(
                SuperDocError(
                    'Host watchdog timeout; host process will be restarted on next request.',
                    code=HOST_DISCONNECTED,
                    details={'method': method, 'timeout_ms': watchdog_ms},
                ),
            )
        self._kill_and_reset()
        return SuperDocError(
            f'Host watchdog timed out waiting for {method}.',
            code=HOST_TIMEOUT,
            details={'method': method, 'timeout_ms': watchdog_ms},
        )

    def _write_request(self, method: str, params: Any) -> int:
        """Write a JSON-RPC request without waiting for a response."""
        process = self._process
        if not process or not process.stdin:
            raise SuperDocError('Host process is not available.', code=HOST_DISCONNECTED)
        request_id = self._next_request_id
        self._next_request_id += 1
        line = encode_jsonrpc_request(request_id, method, params)
        process.stdin.write(line.encode('utf-8'))
        process.stdin.flush()
        return request_id

    def _on_reader_eof(self, reader: _SyncReader) -> None:
        if self._state == _State.DISPOSING:
            return
        reader.report_disconnect(SuperDocError('Host process disconnected.', code=HOST_DISCONNECTED))

    def _kill_and_reset(self) -> None:
        """Kill the host process and reset to DISCONNECTED."""
        process = self._process
        if process:
            try:
                process.kill()
            except Exception:
                pass
            try:
                process.wait(timeout=2)
            except Exception:
                pass
        self._cleanup()

    def _cleanup(self) -> None:
        """Clear all process state. Transition to DISCONNECTED."""
        process = self._process
        reader = self._reader
        self._reader = None
        if reader is not None:
            reader.join(2)
        if process is not None:
            for stream in (process.stdin, process.stdout):
                if stream is not None:
                    try:
                        stream.close()
                    except Exception:
                        pass
        self._process = None
        self._host_features.clear()
        self._state = _State.DISCONNECTED


# ---------------------------------------------------------------------------
# AsyncHostTransport
# ---------------------------------------------------------------------------

class AsyncHostTransport:
    """Asynchronous host transport with a background reader task.

    Maintains a dict[int, asyncio.Future] of pending requests. A background
    asyncio.Task reads stdout lines and dispatches each response to its matching
    future by request ID.
    """

    def __init__(
        self,
        cli_bin: str,
        *,
        env: Optional[Dict[str, str]] = None,
        startup_timeout_ms: int = 5_000,
        shutdown_timeout_ms: Optional[int] = None,
        request_timeout_ms: Optional[int] = None,
        watchdog_timeout_ms: int = DEFAULT_WATCHDOG_TIMEOUT_MS,
        max_queue_depth: int = 100,
        stdout_buffer_limit_bytes: int = DEFAULT_STDOUT_BUFFER_LIMIT_BYTES,
        default_change_mode: Optional[ChangeMode] = None,
        user: Optional[Dict[str, str]] = None,
        host_heap_size_mb: Optional[int] = None,
    ) -> None:
        validate_host_heap_size_mb(host_heap_size_mb)
        self._host_heap_size_mb = host_heap_size_mb
        self._cli_bin = cli_bin
        self._env = env or {}
        self._startup_timeout_ms = startup_timeout_ms
        self._shutdown_timeout_ms = shutdown_timeout_ms if shutdown_timeout_ms is not None else resolve_watchdog_timeout(
            max(DEFAULT_WATCHDOG_TIMEOUT_MS, watchdog_timeout_ms), request_timeout_ms=request_timeout_ms,
        )
        self._request_timeout_ms = request_timeout_ms
        self._watchdog_timeout_ms = watchdog_timeout_ms
        self._max_queue_depth = max_queue_depth
        self._stdout_buffer_limit_bytes = stdout_buffer_limit_bytes
        self._default_change_mode = default_change_mode
        self._user = user

        self._process: Optional[asyncio.subprocess.Process] = None
        self._reader_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        self._shutdown_task: Optional[asyncio.Task[None]] = None
        self._idle_exit: Optional[asyncio.subprocess.Process] = None
        self._pending: Dict[int, asyncio.Future] = {}
        self._state = _State.DISCONNECTED
        self._next_request_id = 1
        self._host_features: set[str] = set()
        self._connecting: Optional[asyncio.Future] = None
        self._stopping = False
        self._notifications = NotificationHub()

    # -- Lifecycle -----------------------------------------------------------

    async def connect(self) -> None:
        """Ensure the host process is running and handshake is complete."""
        await self._ensure_connected()

    def subscribe(self, capacity: int = DEFAULT_NOTIFICATION_CAPACITY) -> AsyncNotifications:
        return self._notifications.subscribe_async(capacity)

    async def _await_in_flight_cleanup(self) -> None:
        """Wait for an already-running cleanup task, if any."""
        existing = self._cleanup_task
        if existing and not existing.done():
            try:
                await asyncio.shield(existing)
            except asyncio.CancelledError:
                raise
            except Exception:
                pass

    async def dispose(self) -> None:
        """Wait for the same host exit from every concurrent disposal call."""
        shutdown = self._shutdown_task
        if shutdown is None:
            shutdown = asyncio.create_task(self._shutdown())
            self._shutdown_task = shutdown
            shutdown.add_done_callback(self._finish_shutdown)
        cancellation: Optional[asyncio.CancelledError] = None
        # Let the host finish writing its recovery copy within its existing
        # deadline, even if the caller is cancelled again while waiting.
        while not shutdown.done():
            try:
                await asyncio.wait((shutdown,))
            except asyncio.CancelledError as error:
                cancellation = error
        try:
            shutdown.result()
        except SuperDocError as failure:
            if cancellation is not None:
                raise cancellation from failure
            raise
        if cancellation is not None:
            raise cancellation

    def _finish_shutdown(self, shutdown: asyncio.Task[None]) -> None:
        self._shutdown_task = None
        # The last waiting caller may already have been canceled.
        if not shutdown.cancelled():
            shutdown.exception()

    async def _shutdown(self) -> None:
        try:
            await self._shutdown_host()
        finally:
            self._notifications.close()

    async def _shutdown_host(self) -> None:
        if self._state in (_State.DISCONNECTED, _State.DISPOSING):
            await self._await_in_flight_cleanup()
            exited, self._idle_exit = self._idle_exit, None
            if exited is not None:
                _check_shutdown(exited.returncode, False, self._state_directory)
            return

        self._stopping = True
        self._state = _State.DISPOSING

        process = self._process
        if process is None:
            self._state = _State.DISCONNECTED
            self._stopping = False
            return

        timed_out = False
        try:
            # Completion is the process exit. An acknowledgement only starts the host's shutdown.
            if process.returncode is None and process.stdin is not None:
                request_id = self._next_request_id
                self._next_request_id += 1
                frame = encode_jsonrpc_request(request_id, 'host.shutdown', {})
                try:
                    process.stdin.write(frame.encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    pass
            await asyncio.wait_for(process.wait(), timeout=self._shutdown_timeout_ms / 1000)
        except asyncio.TimeoutError:
            timed_out = True
        finally:
            # Cleanup also kills and reaps a process that outlived the deadline.
            await self._cleanup(None)
            self._stopping = False
        _check_shutdown(process.returncode, timed_out, self._state_directory)

    @property
    def state(self) -> str:
        return self._state.value

    # -- Invocation ----------------------------------------------------------

    async def invoke(
        self,
        operation: Dict[str, Any],
        params: Dict[str, Any],
        *,
        timeout_ms: Optional[int] = None,
        stdin_bytes: Optional[bytes] = None,
        collaboration_auth: Optional[Dict[str, str]] = None,
        identity_claim: Optional[str] = None,
    ) -> Any:
        """Invoke an SDK operation over the selected host transport."""
        params = _capture_revision_provenance(params)
        if self._state == _State.DISPOSING:
            raise SuperDocError('Host is disposing.', code=HOST_DISCONNECTED)

        operation_id = operation.get('operationId')
        normalized_collaboration_auth, normalized_identity_claim = _validate_per_open_options(
            operation_id, collaboration_auth, identity_claim,
        )
        await self._ensure_connected()
        _require_per_open_features(
            self._host_features, normalized_collaboration_auth, normalized_identity_claim,
        )


        watchdog = resolve_watchdog_timeout(
            self._watchdog_timeout_ms, timeout_ms, self._request_timeout_ms,
        )
        argv = build_operation_argv(
            operation, params,
            timeout_ms=timeout_ms,
            default_change_mode=self._default_change_mode,
            user=self._user,
        )
        payload = build_cli_invoke_payload(
            argv, stdin_bytes, normalized_collaboration_auth, normalized_identity_claim,
        )
        structured = (
            build_structured_read_input(
                operation, params, stdin_bytes, normalized_collaboration_auth, encoded_argv=argv,
            )
            if 'cli.invoke.structuredReads' in self._host_features
            and normalized_identity_claim is None else None
        )
        if structured is not None:
            payload = {'operationId': operation_id, 'input': structured}
            if timeout_ms is not None:
                payload['timeoutMs'] = timeout_ms
        result = await self._send_request('cli.invoke', payload, watchdog)

        if not isinstance(result, dict):
            raise SuperDocError(
                'Host returned invalid cli.invoke result.',
                code=HOST_PROTOCOL_ERROR,
                details={'result': result},
            )

        return result.get('data')

    # -- Internal ------------------------------------------------------------

    async def _ensure_connected(self) -> None:
        """Lazy connect: spawn and handshake if not already connected."""
        if self._shutdown_task is not None and not self._shutdown_task.done():
            raise SuperDocError('Host is disposing.', code=HOST_DISCONNECTED)

        # Drain any in-flight teardown before spawning a new host. Without
        # this, a concurrent reader-triggered cleanup would still be running
        # when _start_host reassigns self._process / self._reader_task; the
        # cleanup task would then cancel the fresh reader and kill the fresh
        # process. shield() so we don't cancel the cleanup if our caller is.
        cleanup = self._cleanup_task
        if cleanup and not cleanup.done():
            try:
                await asyncio.shield(cleanup)
            except asyncio.CancelledError:
                raise
            except Exception:
                pass

        if self._state == _State.CONNECTED and self._process and self._process.returncode is None:
            return

        if self._connecting is not None:
            await self._connecting
            return

        # Use a Task for single-flight connect. All concurrent callers await
        # the same task, so the exception is always consumed — no "Future
        # exception was never retrieved" noise.
        self._connecting = asyncio.ensure_future(self._start_host())
        try:
            await self._connecting
        finally:
            self._connecting = None

    async def _start_host(self) -> None:
        """Spawn the host process and perform capability handshake."""
        self._idle_exit = None
        self._state = _State.CONNECTING

        env = build_host_environment(dict(os.environ), self._env, self._host_heap_size_mb)
        self._state_directory = _host_state_directory(env)
        command, prefix_args = resolve_invocation(self._cli_bin)
        args = (
            [*prefix_args, 'host', '--stdio']
        )

        try:
            # ``limit`` raises asyncio's StreamReader buffer above its 64 KiB
            # default; host responses are single JSON lines and can exceed it.
            self._process = await asyncio.create_subprocess_exec(
                command, *args,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                env=env,
                limit=self._stdout_buffer_limit_bytes,
            )
            logger.debug('Host spawned (pid=%s, bin=%s).', self._process.pid, self._cli_bin)
        except Exception as exc:
            self._state = _State.DISCONNECTED
            raise SuperDocError(
                f'Failed to start host process: {exc}',
                code=HOST_HANDSHAKE_FAILED,
                details={'message': str(exc)},
            ) from exc

        # Start background reader task.
        self._reader_task = asyncio.ensure_future(self._reader_loop())

        # Handshake.
        try:
            capabilities = await self._send_request(
                'host.capabilities', {}, self._startup_timeout_ms,
            )
            validate_capabilities(
                capabilities,
                tuple(SDK_POLICY['cliRequiredFeatures']),
            )
            self._host_features = set(capabilities['features'])
            logger.debug(
                'Handshake complete (version=%s, features=%s).',
                capabilities.get('protocolVersion') if isinstance(capabilities, dict) else '?',
                capabilities.get('features') if isinstance(capabilities, dict) else '?',
            )
        except SuperDocError:
            await self._kill_and_reset()
            raise
        except Exception as exc:
            await self._kill_and_reset()
            raise SuperDocError(
                'Host handshake failed.',
                code=HOST_HANDSHAKE_FAILED,
                details={'message': str(exc)},
            ) from exc

        self._state = _State.CONNECTED

    async def _reader_loop(self) -> None:
        """Background task: read stdout lines and dispatch to pending futures."""
        process = self._process
        if not process or not process.stdout:
            return

        try:
            while True:
                try:
                    raw = await process.stdout.readline()
                except ValueError as exc:
                    # asyncio.StreamReader.readline() re-raises LimitOverrunError
                    # from readuntil() as ValueError when a single line exceeds
                    # `limit` (see CPython asyncio/streams.py). The host is still
                    # alive — schedule cleanup so a later dispose() doesn't
                    # short-circuit on DISCONNECTED state. Scoped to readline()
                    # only so unrelated ValueErrors from dispatch aren't
                    # reclassified as a buffer-limit error. _schedule_cleanup
                    # is a no-op when _stopping is set (graceful dispose path).
                    logger.debug('Reader loop buffer overflow: %s', exc)
                    self._schedule_cleanup(SuperDocError(
                        'Host response exceeded stdout buffer limit. '
                        'Raise stdout_buffer_limit_bytes to accommodate larger responses.',
                        code=HOST_PROTOCOL_ERROR,
                        details={
                            'message': str(exc),
                            'stdout_buffer_limit_bytes': self._stdout_buffer_limit_bytes,
                        },
                    ))
                    return

                if not raw:
                    # An idle exit has no outstanding request to report it.
                    if not self._stopping and not self._pending:
                        self._idle_exit = process
                    break

                decoded = raw.decode('utf-8', errors='replace')
                msg = parse_jsonrpc_line(decoded)

                if isinstance(msg, JsonRpcNotification):
                    logger.debug('Notification received: method=%s', msg.method)
                    self._notifications.publish(msg)
                    continue

                if isinstance(msg, InvalidFrame):
                    continue

                if isinstance(msg, JsonRpcError):
                    future = self._pending.pop(msg.id, None)
                    if future and not future.done():
                        future.set_exception(map_jsonrpc_error(msg.error))
                    continue

                if isinstance(msg, JsonRpcResponse):
                    future = self._pending.pop(msg.id, None)
                    if future and not future.done():
                        future.set_result(msg.result)
                    continue

        except asyncio.CancelledError:
            return
        except Exception as exc:
            logger.debug('Reader loop error: %s', exc)

        # Reader exited (EOF or unexpected error) — tear down the process so
        # no orphaned host is left running, then reject pending futures.
        # _schedule_cleanup is a no-op when _stopping is set (graceful
        # dispose path) so we don't race the dispose teardown.
        exit_code = process.returncode
        self._schedule_cleanup(SuperDocError(
            'Host process disconnected.',
            code=HOST_DISCONNECTED,
            details={'exit_code': exit_code, 'signal': None},
        ))

    async def _send_request(
        self,
        method: str,
        params: Any,
        watchdog_ms: int,
        *,
        request_timeout_ms: Optional[int] = None,
    ) -> Any:
        """Send a JSON-RPC request and await the matching response future."""
        process = self._process
        if not process or not process.stdin:
            raise SuperDocError('Host process is not available.', code=HOST_DISCONNECTED)

        if len(self._pending) >= self._max_queue_depth:
            raise SuperDocError(
                'Host request queue is full.',
                code=HOST_QUEUE_FULL,
                details={'max_queue_depth': self._max_queue_depth},
            )

        request_id = self._next_request_id
        self._next_request_id += 1

        line = encode_jsonrpc_request(
            request_id, method, params, request_timeout_ms=request_timeout_ms,
        )
        logger.debug('Request #%d: method=%s', request_id, method)

        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()
        self._pending[request_id] = future

        try:
            try:
                process.stdin.write(line.encode('utf-8'))
                await process.stdin.drain()
            except Exception as exc:
                self._pending.pop(request_id, None)
                if not future.done():
                    future.cancel()
                await self._kill_and_reset()
                raise SuperDocError(
                    'Failed to write request to host process.',
                    code=HOST_DISCONNECTED,
                    details={'method': method},
                ) from exc

            result = await asyncio.wait_for(future, timeout=watchdog_ms / 1000)
            logger.debug('Response #%d: ok', request_id)
            return result
        except asyncio.CancelledError:
            self._pending.pop(request_id, None)
            if not future.done():
                future.cancel()
            elif not future.cancelled():
                # A response may have arrived while stdin was draining.
                future.exception()
            raise
        except asyncio.TimeoutError:
            self._pending.pop(request_id, None)
            logger.debug('Timeout #%d: method=%s, timeout_ms=%d', request_id, method, watchdog_ms)
            # Kill the process — all other pending requests will fail via reader EOF.
            await self._kill_and_reset()
            raise SuperDocError(
                f'Host watchdog timed out waiting for {method}.',
                code=HOST_TIMEOUT,
                details={'method': method, 'timeout_ms': watchdog_ms},
            )

    def _reject_all_pending(self, error: SuperDocError) -> None:
        """Reject all pending futures with the given error."""
        pending = list(self._pending.values())
        self._pending.clear()
        for future in pending:
            if not future.done():
                future.set_exception(error)

    async def _kill_and_reset(self) -> None:
        """Kill the host process and reset to DISCONNECTED.

        Coordinates with `_schedule_cleanup` so callers (e.g. `_send_request`
        on watchdog timeout or stdin write failure) don't run a parallel
        `_cleanup` that races a reader-triggered cleanup on
        `_reject_all_pending` and `process.kill`. If a cleanup is already in
        flight, await it; otherwise own a fresh task in the same slot so a
        later concurrent caller sees us instead of starting its own.

        shield() the await so caller cancellation (e.g. an `invoke()` task
        that times out and is then cancelled by the user) does NOT propagate
        into `_cleanup` — interrupting cleanup mid-flight would leak the
        subprocess and wedge state in DISPOSING.
        """
        existing = self._cleanup_task
        if existing and not existing.done():
            try:
                await asyncio.shield(existing)
            except asyncio.CancelledError:
                raise
            except Exception:
                pass
            return
        self._state = _State.DISPOSING
        task = asyncio.create_task(self._cleanup(
            SuperDocError('Host process disconnected.', code=HOST_DISCONNECTED),
        ))
        self._cleanup_task = task
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            raise
        except Exception:
            pass

    def _schedule_cleanup(self, error: SuperDocError) -> None:
        """Fire-and-forget teardown from inside the reader task.

        Why a separate task: `_cleanup` cancels and awaits `self._reader_task`.
        Awaiting it from inside the reader itself would deadlock — so we punt
        to a fresh task, and by the time it runs the reader has already
        returned (so cancel+await is a no-op).

        Synchronously flips state to DISPOSING so concurrent `invoke()` callers
        observe the failed transport immediately rather than passing the
        CONNECTED fast path and blocking on a future the dead reader can never
        resolve until `watchdog_timeout_ms`.

        Skips when `_stopping` is set: a graceful `dispose()` is already
        tearing down, and a parallel cleanup task would race on
        `_reject_all_pending` and `process.kill`.

        Idempotent: if a cleanup is already in flight, subsequent errors are
        dropped — the first one wins. Callers may observe completion via
        `self._cleanup_task`.
        """
        if self._stopping:
            return
        if self._cleanup_task and not self._cleanup_task.done():
            return
        self._state = _State.DISPOSING
        self._cleanup_task = asyncio.create_task(self._cleanup(error))

    async def _cleanup(self, error: Optional[SuperDocError]) -> None:
        """Cancel reader, kill process, reject pending, reset state.

        Capture handles and flip user-visible state SYNCHRONOUSLY at the top
        before any awaits. That way, even if cancellation arrives during
        `process.wait()`, observers see a consistent "torn down" transport
        (state DISCONNECTED, _process None, pending futures rejected) rather
        than a half-disposed one. The async work below is best-effort
        process reaping.
        """
        # Snapshot and clear before any await so concurrent callers see a
        # fully torn-down transport from this point on.
        reader_task = self._reader_task
        process = self._process
        self._reader_task = None
        self._process = None
        self._host_features.clear()
        self._state = _State.DISCONNECTED

        if error is not None:
            self._reject_all_pending(error)
            self._notifications.disconnect(error)
        else:
            # Dispose path — reject remaining with generic disconnect.
            self._reject_all_pending(
                SuperDocError('Host process was disposed.', code=HOST_DISCONNECTED),
            )

        try:
            if reader_task and not reader_task.done():
                reader_task.cancel()
                try:
                    await reader_task
                except (asyncio.CancelledError, Exception):
                    pass

            if process:
                try:
                    process.kill()
                except Exception:
                    pass
                try:
                    await asyncio.wait_for(process.wait(), timeout=2)
                except (asyncio.TimeoutError, asyncio.CancelledError, Exception):
                    pass
        finally:
            # Release the task handle if we are the in-flight cleanup task,
            # so introspection doesn't surface a stale done handle and the
            # next teardown gets a fresh slot. Skip when called inline (e.g.
            # from dispose) — that current task is not our cleanup task.
            try:
                current = asyncio.current_task()
            except RuntimeError:
                current = None
            if current is not None and self._cleanup_task is current:
                self._cleanup_task = None

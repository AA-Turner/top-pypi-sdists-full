"""RelayTransport (an httpx transport): a training process's HTTP goes through the Probe service
(`api.call`, plan D10). Everything the SDK builds here (headers, auth, the body) is packaged and sent
there; the answer comes back as an httpx.Response, so retries and error mapping stay `Transport`'s.
`pick_http_transport` decides once per process: the relay for the SDK, httpx's own under a service. A
sandboxed job the socket is refused to sends through the drop folder (`_send_through_drop`, N1-3)."""

from __future__ import annotations

import base64
import contextlib
import os
import select
import socket
import tempfile
import threading
import time
from collections.abc import Iterator

import httpx

from probe.foundation.tls.server_ca import CA_BUNDLE_ENV, CA_HOSTS_ENV, get_ca_env
from probe.generated.units import BYTES_PER_KIB, BYTES_PER_MIB, MS_PER_SECOND

#: On a request whose body is a file range: `(fd, offset, length)`. The relay passes the open file
#: (the service reads it with `pread`) instead of reading it here (`blobs.py`).
FILE_BODY_EXTENSION = "probe.file_body"
#: On a download (`blobs.get_url`, `download_to`): its byte budget (0: none). It rides the bulk
#: lane, and the relay stops a body past the budget (H3).
DOWNLOAD_EXTENSION = "probe.download"
#: On a download to a file (`download_to`): the destination's folder. A body past the inline size
#: is written into a temp file there (M-3), named on the response (`SINK_PATH_EXTENSION`), so the
#: caller renames it into place instead of copying it.
SINK_DIR_EXTENSION = "probe.sink_dir"
SINK_PATH_EXTENSION = "probe.sink_path"
#: A body up to this size rides in the request; a bigger one in an unlinked temp file's fd.
INLINE_BYTES = 512 * BYTES_PER_KIB
#: How long the answer may stay silent past the request's own timeouts (the service sends
#: `api.progress` while a body streams, so a long download is never cut by this).
MARGIN_S = 5.0
#: How long past the caller's deadline scope its answer may still come (the service's own lag).
DEADLINE_GRACE_S = 1.0
#: A file body's slowest upload this allows before giving up on the answer (bytes a second).
SLOWEST_UPLOAD_BPS = 256 * 1024
#: On a GET read as it comes (the live events' SSE, `Transport.open_stream`): the service holds the response
#: and writes its body into a socket this process reads (`api.call` with `stream: true`).
STREAM_EXTENSION = "probe.stream"
#: On a held stream's response: ends it from any thread (`SocketBody.cut`, `streams.cut_stream`).
CUT_EXTENSION = "probe.cut"
#: Test-only: "off" sends every request from this process (the suite's fakes stand in for HTTP).
RELAY_ENV = "PROBE_API_RELAY"
#: Through the drop folder, one body file at a time per process (D-N1-13): its extra disk is one part.
_BODY_FILE_SLOT = threading.RLock()  # reentrant: a signal handler's send on the same thread goes ahead


def _reset_body_file_slot() -> None:
    global _BODY_FILE_SLOT
    _BODY_FILE_SLOT = threading.RLock()  # a fork while a parent thread held it (a DataLoader worker)


if hasattr(os, "register_at_fork"):  # POSIX only
    os.register_at_fork(after_in_child=_reset_body_file_slot)
#: The network settings a relayed request carries (the service sends through them, not its own).
NETWORK_NAMES = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "SSL_CERT_FILE", "SSL_CERT_DIR",
                 "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", CA_BUNDLE_ENV, CA_HOSTS_ENV)
#: On a relayed request: the CA its own server is trusted with, as the service takes it (`server_ca.get_ca_env`).
CA_ENV_EXTENSION = "probe.ca_env"


class RelayTransport(httpx.BaseTransport):
    """httpx's transport interface over `api.call`. No service, or a request it never sent:
    `httpx.ConnectError` (replayable); one sent with a hello that went unanswered (`is_sent`), or an answer
    that broke off: `httpx.ReadError` (replayed only for GET/PUT); one that made no sense:
    `httpx.RemoteProtocolError`."""

    def __init__(self) -> None:
        from probe.foundation.tls.tls import load_cas

        #: Read once, as the client is set up, and again while the home it is read from has not answered.
        self._server_cas = load_cas()

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        from probe.foundation.service_api import handoff
        from probe.foundation.service_api.service_api import ServiceError
        from probe.foundation.service_api.wire import Method

        from probe.foundation.service_api.transports import FdsUnsupportedError, set_answer_deadline

        handoff.hold_open()  # the service stays up while this process sends through it
        if not self._server_cas.is_whole:
            from probe.foundation.tls.tls import load_cas

            self._server_cas = load_cas()
        # What it does not say yet, the service takes from its own config.
        request.extensions[CA_ENV_EXTENSION] = get_ca_env(str(request.url), self._server_cas)
        if handoff.is_through_drop():
            return _send_through_drop(request)
        if request.extensions.get(STREAM_EXTENSION):
            return _open_stream(request)
        sink = _open_sink(request)  # the answer's body past INLINE_BYTES: this process's own file
        try:
            parameters, fds, closer, body_length = _pack_request(request, sink)
            try:
                with set_answer_deadline(_get_answer_until()):
                    answer = handoff.request(Method.API_CALL, parameters,
                                             timeout=_answer_timeout(request, body_length), fds=fds)
            except FdsUnsupportedError:  # this very call found the socket refused (N1-3): never sent
                answer = _THROUGH_DROP
            except (handoff.ServiceUnavailable, ServiceError) as exc:
                raise _make_service_error(exc, request) from exc
            except TimeoutError as exc:
                raise _make_wait_error(exc, request) from exc
            except (OSError, ValueError) as exc:
                raise httpx.ReadError(f"the Probe service's answer broke off: {exc!r}", request=request) from exc
            finally:
                closer()
            if answer is _THROUGH_DROP:
                _discard_sink(sink)
                return _send_through_drop(request)
            response = _to_response(answer, request, sink)
        except BaseException:
            _discard_sink(sink)
            raise
        return response


def _make_service_error(exc: Exception, request: httpx.Request, *, action: str = "send it") -> httpx.TransportError:
    """A service's `ServiceUnavailable` or `ServiceError` as httpx's: one sent with an unanswered hello (`is_sent`)
    may still run, so a `ReadError`, replayed only where safe (H6); any other was never sent: a `ConnectError`."""
    if getattr(exc, "is_sent", False):
        return httpx.ReadError(f"the Probe service took it but did not answer: {exc}", request=request)
    return httpx.ConnectError(f"the Probe service did not {action}: {exc}", request=request)


#: `handle_request`'s word for a call the drop folder carries instead.
_THROUGH_DROP = object()


_NO_STREAM_OVER_DROP = ("a sandboxed job reaches the Probe service through its drop folder, which carries no live "
                        "stream; the run's beat delivers instead")


class StreamNotRelayedError(RuntimeError):
    """A held stream (the live events' SSE) through the drop folder, which passes no socket (N1-3): not offered,
    so a follower stops (`probe.events`) and its caller's own path delivers (a run's beat)."""


def _send_through_drop(request: httpx.Request) -> httpx.Response:
    """`api.call` through the drop folder (N1-3): no fds cross it, so a body past INLINE_BYTES, or a file range,
    goes as a body file (one at a time), and an answer's body past it comes back in one the call names."""
    from probe.foundation.service_api import handoff
    from probe.foundation.service_api.transports import make_body_name, remove_body_file, save_body_file

    if request.extensions.get(STREAM_EXTENSION):
        raise StreamNotRelayedError(_NO_STREAM_OVER_DROP)
    file_body = request.extensions.get(FILE_BODY_EXTENSION)
    source = request.read() if file_body is None else tuple(int(each) for each in file_body)
    length = len(source) if file_body is None else source[2]
    if file_body is None and length <= INLINE_BYTES:
        parameters = {**_pack_head(request), "body_sink_file": make_body_name()}
        if source:
            parameters["body"] = base64.b64encode(source).decode("ascii")
        return _call_through_drop(request, parameters, length)
    if not handoff.is_body_file_served():
        raise httpx.ConnectError("the Probe service did not send it: this machine's Probe service is older and "
                                 "reads no body file from the drop folder", request=request)
    with _BODY_FILE_SLOT:
        try:
            name = save_body_file(source)
        except OSError as exc:  # a full disk: never sent, the write waits and retries
            raise httpx.ConnectError(f"the Probe service did not send it: its body could not be written into the "
                                     f"drop folder: {exc}", request=request) from exc
        except ValueError as exc:
            raise httpx.RemoteProtocolError(str(exc), request=request) from exc
        try:  # its head after the wait and the copy: the deadline it carries is what is left now (M3)
            parameters = {**_pack_head(request), "body_sink_file": make_body_name(),
                          "body_file": {"name": name, "length": length}, "lane": "bulk"}
            return _call_through_drop(request, parameters, length)
        finally:
            remove_body_file(name)  # the service took it already, or never will


def _call_through_drop(request: httpx.Request, parameters: dict, body_length: int) -> httpx.Response:
    from probe.foundation.service_api import handoff
    from probe.foundation.service_api.service_api import ServiceError
    from probe.foundation.service_api.transports import set_answer_deadline, take_body_file
    from probe.foundation.service_api.wire import Method

    try:
        with set_answer_deadline(_get_answer_until()):
            answer = handoff.request(Method.API_CALL, parameters, timeout=_answer_timeout(request, body_length))
    except (handoff.ServiceUnavailable, ServiceError) as exc:
        raise _make_service_error(exc, request) from exc
    except TimeoutError as exc:  # before OSError: a wait the caller's deadline cut is the SDK's timeout
        raise _make_wait_error(exc, request) from exc
    except (OSError, ValueError) as exc:
        raise httpx.ReadError(f"the Probe service's answer broke off: {exc!r}", request=request) from exc
    sink = None
    if isinstance(answer, dict) and answer.get("body_file") is not None:
        try:
            sink = take_body_file(answer["body_file"], answer.get("body_in_sink"))
        except (OSError, ValueError) as exc:
            raise httpx.ReadError(f"the Probe service's answer body cannot be read: {exc}", request=request) from exc
    try:
        return _to_response(answer, request, sink)
    except BaseException:
        if sink is not None:
            _discard_sink(sink)
        raise


def _open_stream(request: httpx.Request) -> httpx.Response:
    """A held GET through the service: it answers at the response's headers, then writes the body into the
    socket passed with the call; the response reads it (`SocketBody`)."""
    from probe.foundation.service_api import handoff
    from probe.foundation.service_api.service_api import ServiceError
    from probe.foundation.service_api.transports import FdsUnsupportedError
    from probe.foundation.service_api.wire import Method

    ours, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        parameters = {
            "method": request.method, "url": str(request.url), "stream": True, "body_sink": {"index": 0},
            "headers": [[name, value] for name, value in request.headers.multi_items()],
            "timeout": {k: v for k, v in (request.extensions.get("timeout") or {}).items() if v is not None},
        }
        env = _get_request_env(request)
        if env:
            parameters["env"] = env
        try:
            answer = handoff.request(Method.API_CALL, parameters, timeout=_answer_timeout(request, 0),
                                     fds=[theirs.fileno()])
        except FdsUnsupportedError as exc:  # this very call found the socket refused (N1-3)
            raise StreamNotRelayedError(_NO_STREAM_OVER_DROP) from exc
        except (handoff.ServiceUnavailable, ServiceError) as exc:
            raise _make_service_error(exc, request, action="open the stream") from exc
        except (OSError, ValueError) as exc:
            raise httpx.ReadError(f"the Probe service's answer broke off: {exc!r}", request=request) from exc
    except BaseException:
        ours.close()
        raise
    finally:
        theirs.close()  # the service holds its own copy
    if not (isinstance(answer, dict) and answer.get("streaming") is True):
        ours.close()
        return _to_response(answer, request, None)
    try:
        status = int(answer["status"])
        headers = [(str(name), str(value)) for name, value in answer.get("headers") or []]
    except (KeyError, TypeError, ValueError) as exc:
        ours.close()
        raise httpx.RemoteProtocolError(f"the Probe service's answer made no sense: {exc!r}", request=request) from exc
    body = SocketBody(ours, (request.extensions.get("timeout") or {}).get("read"))
    return httpx.Response(status, headers=headers, request=request, stream=body, extensions={CUT_EXTENSION: body.cut})


class SocketBody(httpx.SyncByteStream):
    """A held stream's body: what the service writes into this end of the socket pair, as it comes. Silence past
    the read timeout is `httpx.ReadTimeout`. `cut()` (any thread) and `close()` shut the socket itself down, so
    the reader wakes and the service's next write fails, even while a forked child (a DataLoader worker) still
    holds a copy; a child's own close shuts nothing. `poll`, never `select`: the fd may be past 1023."""

    def __init__(self, sock: socket.socket, read_timeout: float | None) -> None:
        self.sock = sock
        self.read_timeout = read_timeout
        self._pid = os.getpid()
        self._is_closed = False
        self._lock = threading.Lock()

    def __iter__(self) -> Iterator[bytes]:
        poller = select.poll()
        poller.register(self.sock.fileno(), select.POLLIN)
        wait_ms = None if self.read_timeout is None else self.read_timeout * MS_PER_SECOND
        while not self._is_closed:
            if not poller.poll(wait_ms):
                raise httpx.ReadTimeout("the Probe service sent nothing for the read timeout")
            try:
                chunk = self.sock.recv(64 * 1024)
            except OSError:
                return
            if not chunk:
                return
            yield chunk

    def cut(self) -> None:
        """End the stream from any thread: the reader wakes, the service stops."""
        with self._lock:
            if not self._is_closed and os.getpid() == self._pid:
                with contextlib.suppress(OSError):
                    self.sock.shutdown(socket.SHUT_RDWR)

    def close(self) -> None:
        with self._lock:
            if self._is_closed:
                return
            self._is_closed = True
            if os.getpid() == self._pid:
                with contextlib.suppress(OSError):
                    self.sock.shutdown(socket.SHUT_RDWR)
            self.sock.close()


def _open_sink(request: httpx.Request):
    """Where a big answer's body goes: a temp file in the destination's folder for a download to a
    file (renamed into place after), else an unlinked one."""
    folder = request.extensions.get(SINK_DIR_EXTENSION)
    if folder:
        return tempfile.NamedTemporaryFile(dir=folder, prefix=".probe-download-", delete=False)
    return tempfile.TemporaryFile()


def _discard_sink(sink) -> None:
    with contextlib.suppress(OSError):
        sink.close()
    name = getattr(sink, "name", None)
    if isinstance(name, str):
        with contextlib.suppress(OSError):
            os.unlink(name)


def _pack_request(request: httpx.Request, sink):
    """`api.call`'s parameters, its fds (a file body, then the sink), what closes what this
    opened, and the body's length."""
    parameters = _pack_head(request)
    fds: list[int] = []
    closer = lambda: None  # noqa: E731
    file_body = request.extensions.get(FILE_BODY_EXTENSION)
    if file_body is not None:
        fd, offset, length = file_body
        parameters["body_fd"] = {"index": 0, "offset": int(offset), "length": int(length)}
        fds.append(fd)
        body_length = int(length)
    else:
        body = request.read()
        body_length = len(body)
        if len(body) <= INLINE_BYTES:
            if body:
                parameters["body"] = base64.b64encode(body).decode("ascii")
        else:
            spill = tempfile.TemporaryFile()  # unlinked: only the fd crosses
            spill.write(body)
            spill.flush()
            parameters["body_fd"] = {"index": 0, "offset": 0, "length": len(body)}
            parameters["lane"] = "bulk"
            fds.append(spill.fileno())
            closer = spill.close
    parameters["body_sink"] = {"index": len(fds)}
    fds.append(sink.fileno())
    return parameters, fds, closer, body_length


def _pack_head(request: httpx.Request) -> dict:
    """`api.call`'s parameters but its body and sink: the request, its timeouts, deadline, network and lane."""
    parameters: dict = {
        "method": request.method,
        "url": str(request.url),
        "headers": [[name, value] for name, value in request.headers.multi_items()],
        "timeout": {k: v for k, v in (request.extensions.get("timeout") or {}).items() if v is not None},
    }
    deadline = _get_deadline_s()
    if deadline is not None:
        parameters["deadline"] = deadline
    env = _get_request_env(request)
    if env:
        parameters["env"] = env
    download = request.extensions.get(DOWNLOAD_EXTENSION)
    if download is not None:
        parameters["lane"] = "bulk"
        if download:
            parameters["max_bytes"] = int(download)
    return parameters


def _get_deadline_s() -> float | None:
    """Seconds left of the caller's deadline scope (`deadlines.deadline_scope`), if one is open: a
    call still queued in the service past it never goes out (M3)."""
    from .deadlines import _request_deadline

    deadline = _request_deadline.get()
    return None if deadline is None else max(0.0, deadline - time.monotonic())


def _answer_timeout(request: httpx.Request, body_length: int) -> float:
    """How long the answer may be silent: the request's own timeouts, a margin, and the upload; never past the
    caller's deadline scope and `DEADLINE_GRACE_S` (each attempt gets at most what is left of it, `deadline_scope`),
    so a service gone quiet costs what is left of the deadline, not its four timeouts' sum (cluster smoke S6)."""
    parts = request.extensions.get("timeout") or {}
    total = sum(float(v) if v is not None else 300.0 for v in (parts.get(k) for k in ("connect", "read", "write", "pool")))
    wait = total + MARGIN_S + body_length / SLOWEST_UPLOAD_BPS
    left = _get_deadline_s()
    return wait if left is None else min(wait, left + DEADLINE_GRACE_S)


def _get_answer_until() -> float | None:
    """When (monotonic) the wait for an answer ends however much progress it shows: the caller's deadline scope and
    `DEADLINE_GRACE_S`, or None outside one (a download that keeps coming in is waited for as long as it does)."""
    from .deadlines import _request_deadline

    deadline = _request_deadline.get()
    return None if deadline is None else deadline + DEADLINE_GRACE_S


def _make_wait_error(exc: TimeoutError, request: httpx.Request) -> httpx.TransportError:
    """A wait for the service's answer that timed out: the SDK's own timeout when the caller's deadline cut it
    (`_answer_timeout`, `_get_answer_until`), else an answer that broke off."""
    if _get_deadline_s() == 0.0:
        from .deadlines import DeadlineCutReadTimeout

        return DeadlineCutReadTimeout(f"the Probe service's answer came past the deadline: {exc!r}", request=request)
    return httpx.ReadError(f"the Probe service's answer broke off: {exc!r}", request=request)


def _to_response(answer: object, request: httpx.Request, sink) -> httpx.Response:
    """The answer as httpx's Response: its body inline, or the sink the service wrote it into (L3:
    an answer that makes no sense is the httpx error of a broken response)."""
    if not isinstance(answer, dict):
        raise httpx.RemoteProtocolError("the Probe service answered no response", request=request)
    failed = answer.get("failed")
    if failed is not None:
        raise _to_httpx_error(str(failed), str(answer.get("message") or ""), request)
    if sink is None and answer.get("body_in_sink") is not None:
        raise httpx.RemoteProtocolError("the Probe service wrote a body nowhere it was asked to", request=request)
    try:
        status = int(answer["status"])
        headers = [(str(name), str(value)) for name, value in answer.get("headers") or []]
        extensions = {"http_version": str(answer.get("http_version") or "HTTP/1.1").encode("ascii", "replace")}
        if answer.get("body_in_sink") is not None:
            size = int(answer["body_in_sink"])
            sink.seek(0)
            headers.append(("content-length", str(size)))
            name = getattr(sink, "name", None)
            if isinstance(name, str):
                extensions[SINK_PATH_EXTENSION] = name
            return httpx.Response(status, headers=headers, stream=_SinkBody(sink, size), request=request,
                                  extensions=extensions)
        if sink is not None:
            _discard_sink(sink)
        raw = base64.b64decode(answer.get("body") or "", validate=True)
        return httpx.Response(status, headers=headers, stream=httpx.ByteStream(raw), request=request,
                              extensions=extensions)
    except (KeyError, TypeError, ValueError) as exc:
        raise httpx.RemoteProtocolError(f"the Probe service's answer made no sense: {exc!r}", request=request) from exc


def _to_httpx_error(kind: str, message: str, request: httpx.Request) -> httpx.HTTPError:
    """The httpx error a direct request would have raised; a body over its budget is `download_to`'s
    own ValueError."""
    from probe.foundation.service_api.vocabularies import RelayFailure

    if kind in (RelayFailure.CONNECT, RelayFailure.REFUSED):
        return httpx.ConnectError(message, request=request)
    if kind == RelayFailure.EXPIRED:  # never sent: replayable
        if _get_deadline_s() == 0.0:  # past the caller's deadline: the SDK's timeout, never "unreachable"
            from .deadlines import DeadlineCutPoolTimeout

            return DeadlineCutPoolTimeout(message, request=request)
        return httpx.PoolTimeout(message, request=request)
    if kind == RelayFailure.TIMEOUT:
        return httpx.ReadTimeout(message, request=request)
    if kind == RelayFailure.PROTOCOL:
        return httpx.RemoteProtocolError(message, request=request)
    if kind == RelayFailure.TOO_LARGE:
        raise ValueError("artifact download exceeds its byte budget")  # as `download_to` says it
    return httpx.ReadError(message, request=request)


class _SinkBody(httpx.SyncByteStream):
    """A response body the service wrote into this process's unlinked temp file."""

    def __init__(self, sink, size: int) -> None:
        self.sink = sink
        self.size = size

    def __iter__(self) -> Iterator[bytes]:
        left = self.size
        while left > 0:
            chunk = self.sink.read(min(BYTES_PER_MIB, left))
            if not chunk:
                break
            left -= len(chunk)
            yield chunk

    def close(self) -> None:
        _discard_sink(self.sink)  # a temp file in the destination's folder not renamed into place goes


def _get_request_env(request: httpx.Request) -> dict:
    """`get_network_env`, its server CA only on a request to that server's hosts."""
    env = {name: value for name, value in get_network_env().items() if name not in (CA_BUNDLE_ENV, CA_HOSTS_ENV)}
    return {**env, **(request.extensions.get(CA_ENV_EXTENSION) or {})}


def get_network_env() -> dict:
    """This process's proxy and CA settings (`NETWORK_NAMES`), named as the service takes them
    (`runtime_env_name`): a proxy in upper or lower case, an empty one too (it turns off its other case's, as
    urllib and httpx read them); a mixed-case one (`Https_Proxy`) as its upper case, which urllib reads it as,
    unless that is set, and dropped when empty (urllib ignores it); a CA one in upper case only (`tls` reads no
    other), never empty (it would drop the OS trust)."""
    import os

    wanted = {name.upper() for name in NETWORK_NAMES}
    out: dict[str, str] = {}
    for name, value in os.environ.items():
        upper = name.upper()
        if upper not in wanted:
            continue
        if not upper.endswith("_PROXY"):
            if name == upper and value:
                out[name] = value
        elif name in (upper, upper.lower()):
            out[name] = value
        elif value:
            out.setdefault(upper, value)
    return out


def get_env_proxies(env: dict) -> dict[str, str]:
    """`env`'s proxies by scheme (`no` too), as urllib and httpx read their own environment
    (`urllib.request.getproxies_environment`): every `*_proxy` variable, the lower case winning and an empty
    lower-case one turning its other case's off. The relay's service, the daemon's jail and httpx agree on it."""
    named = [(name, value, name[:-6].lower()) for name, value in env.items() if name.lower().endswith("_proxy")]
    found = {scheme: value for _, value, scheme in named if value}
    for name, value, scheme in named:
        if name.endswith("_proxy"):
            if value:
                found[scheme] = value
            else:
                found.pop(scheme, None)
    return found


def pick_http_transport(surface: str) -> httpx.BaseTransport | None:
    """The httpx transport a default `Transport` sends with: the relay for the SDK outside a
    service (plan D10); None (httpx's own) under a service, for the CLI and MCP surfaces (the
    CLI's commands move under the service, plan A2), and where `PROBE_API_RELAY=off` (tests)."""
    import os

    from probe.foundation.request_identity.surface import Surface
    from probe.foundation.service_api.handoff import is_under_service

    if surface != Surface.SDK.value or is_under_service() or os.environ.get(RELAY_ENV, "").lower() == "off":
        return None
    return RelayTransport()

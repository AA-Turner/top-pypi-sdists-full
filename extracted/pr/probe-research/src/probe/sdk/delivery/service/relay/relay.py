"""Relay: sends the HTTP requests training processes packaged (`api.call`, plan D10) on threads of its
own, two lanes so a heartbeat never waits behind a part upload, one kept-alive httpx client per set of
network settings. An answer's body rides inline when small, else it streams into the file the caller
passed (`body_sink`), with progress events that keep the caller waiting. DESIGN.md beside this file."""

from __future__ import annotations

import base64
import concurrent.futures
import importlib
import os
import threading
import time
from collections.abc import Callable, Iterator

from probe.foundation.service_api.vocabularies import RelayFailure
from probe.generated.units import BYTES_PER_MIB
from .request import ApiCall, FileBody, get_fenced_headers
from .streams import HeldStreams
from .targets import AllowedTargets
from .upstream import (  # noqa: F401 -- _get_proxy_mounts: read here by its tests
    DECODED_DROPS,
    INLINE_BYTES,
    _get_proxy_mounts,
    get_failure_kind,
    get_timeout_parts,
    get_server_cas,
    make_client,
    start_reads,
)

#: Requests sent at once per lane, at most (never the hooks' or commands' threads).
SMALL_THREADS = 8
BULK_THREADS = 8
#: Calls a lane takes in at once (running, or queued for a thread), at most: past it a call is refused at once
#: (never sent, safe to resend), so a slow upstream never queues bodies without limit (memory-leak audit B4).
MAX_PENDING_PER_LANE = 2 * max(SMALL_THREADS, BULK_THREADS)
#: A body is read and written this much at a time.
CHUNK_BYTES = BYTES_PER_MIB
#: While a body streams into the caller's file, a progress event at least this often.
PROGRESS_EVERY_S = 1.0
#: httpx clients kept, one per set of network settings, at most.
MAX_CLIENTS = 8
#: What a call's path loads at its first use (a client's TLS and proxies, an answer's storage grant, the API
#: origins), loaded as the relay starts, on a lane thread: never on the event loop (L6), never mid-call from a venv on
#: a home that stopped answering (cluster smoke S6).
WARM_MODULES = ("httpx", "http.cookiejar", "probe.foundation.tls.tls", "probe.sdk.delivery.transport.relay",
                "probe.sdk.routes", "probe.sdk.settings.hosted", "probe.sdk.settings.settings")


class Relay:
    """`submit(call, progress)` -> a future of `api.call`'s answer (`{status, headers, body |
    body_in_sink}` or `{failed, message}`); never raises into the future. `progress(bytes)` is
    called while a body streams; it answers False once the caller's connection is gone."""

    def __init__(self, *, log: Callable[[str], None] = lambda message: None) -> None:
        self.log = log
        self._lanes = {
            "small": concurrent.futures.ThreadPoolExecutor(SMALL_THREADS, thread_name_prefix="probe-relay"),
            "bulk": concurrent.futures.ThreadPoolExecutor(BULK_THREADS, thread_name_prefix="probe-relay-bulk"),
        }
        #: Each lane's slots: taken before a call is queued, given back by the thread that ran it.
        self._slots = {lane: threading.BoundedSemaphore(MAX_PENDING_PER_LANE) for lane in self._lanes}
        self._lock = threading.Lock()
        #: key -> [client, users]; a client in use is never closed by an eviction (L5).
        self._clients: dict[tuple, list] = {}
        self.targets = AllowedTargets()
        #: Held streams (`stream: true`): their own threads and connections, never a lane's.
        self.streams = HeldStreams(targets=self.targets, log=log)
        self.sent = self.failed = self.expired = self.refused = 0
        #: Calls from a fenced caller (D25): they reach only the API and its storage.
        self.fenced = 0
        self._in_flight = 0
        self._lanes["bulk"].submit(_warm_up)
        self.targets.start_reads()
        start_reads()

    def submit(self, call: ApiCall, progress: Callable[[int], bool] = lambda done: True) -> concurrent.futures.Future:
        with self._lock:
            self._in_flight += 1
        try:
            if call.is_stream:
                future = self.streams.open(call)  # answered at its headers; the body goes on after
            else:
                future = self._submit_to_lane(call, progress)
        except BaseException:
            call.close()
            self._settle()
            raise
        future.add_done_callback(lambda _: self._settle())
        return future

    def _submit_to_lane(self, call: ApiCall, progress: Callable[[int], bool]) -> concurrent.futures.Future:
        """`_send` on the call's lane once a slot admits it; a full lane answers at once (never sent). A call
        already past its caller's deadline is answered `expired` before it takes a slot a live call needs."""
        if self._is_expired(call):
            call.close()
            expired: concurrent.futures.Future = concurrent.futures.Future()
            expired.set_result(self._answer_expired())
            return expired
        slots = self._slots[call.lane]
        if not slots.acquire(blocking=False):
            call.close()
            self._count("refused")
            busy: concurrent.futures.Future = concurrent.futures.Future()
            busy.set_result({"failed": RelayFailure.CONNECT,
                             "message": "busy: the Probe service's relay has too many calls waiting"})
            return busy

        once = threading.Lock()  # a thread that would not start leaves its item queued: one give-back

        def release_slot() -> None:
            if once.acquire(blocking=False):
                slots.release()

        def run_held() -> dict:
            try:
                return self._send(call, progress)
            finally:
                release_slot()

        try:
            return self._lanes[call.lane].submit(run_held)
        except BaseException:
            release_slot()
            raise

    def count_in_flight(self) -> int:
        """Calls taken and not yet answered."""
        with self._lock:
            return self._in_flight

    def _settle(self) -> None:
        with self._lock:
            self._in_flight -= 1

    def public(self) -> dict:
        with self._lock:
            counts = {"sent": self.sent, "failed": self.failed, "expired": self.expired, "refused": self.refused,
                      "fenced": self.fenced, "in_flight": self._in_flight, "clients": len(self._clients)}
        return {**counts, "streams": self.streams.get_counts()}

    def close(self) -> None:
        self.streams.close()
        for pool in self._lanes.values():
            pool.shutdown(wait=False, cancel_futures=True)
        with self._lock:
            entries, self._clients = list(self._clients.values()), {}
        for client, users in entries:
            if users == 0:
                client.close()

    # -- one request ---------------------------------------------------------

    @staticmethod
    def _is_expired(call: ApiCall) -> bool:
        return call.expires_at is not None and time.monotonic() >= call.expires_at

    def _answer_expired(self) -> dict:
        self._count("expired")
        return {"failed": RelayFailure.EXPIRED, "message": "the caller's deadline passed while it waited"}

    def _send(self, call: ApiCall, progress: Callable[[int], bool]) -> dict:
        try:
            if self._is_expired(call):
                return self._answer_expired()
            if call.is_fenced:
                self._count("fenced")
                call.headers = get_fenced_headers(call.headers)
            if not self.targets.is_allowed(call.url, is_fenced=call.is_fenced):
                self._count("refused")
                return {"failed": RelayFailure.REFUSED,
                        "message": "a caller in a sandbox reaches only the Probe API and the storage it hands out"}
            refusal = self.targets.check_key(call.url, call.headers, is_fenced=call.is_fenced)
            if refusal is not None:
                self._count("refused")
                return {"failed": RelayFailure.REFUSED, "message": refusal}
            return self._exchange(call, progress)
        except Exception as exc:  # noqa: BLE001 -- one bad call never stops the relay
            self._count("failed")
            return {"failed": get_failure_kind(exc), "message": f"{type(exc).__name__}: {exc}"[:2000]}
        finally:
            call.close()

    def _exchange(self, call: ApiCall, progress: Callable[[int], bool]) -> dict:
        import httpx

        key, client = self._take_client(call.env)
        try:
            content = call.body if call.file_body is None else _read_file(call.file_body)
            request = client.build_request(
                call.method, call.url, headers=call.headers, content=content,
                timeout=httpx.Timeout(**get_timeout_parts(call.timeout)),
            )
            response = client.send(request, stream=True)
            try:
                answer = self._answer(call, response, progress)
            finally:
                response.close()
        finally:
            self._release_client(key)
        if "failed" in answer:
            self._count("failed")
        else:
            self._count("sent")
        return answer

    def _answer(self, call: ApiCall, response, progress: Callable[[int], bool]) -> dict:
        """The response, decoded: inline up to INLINE_BYTES, else streamed into the caller's file."""
        headers = [[name, value] for name, value in response.headers.multi_items() if name.lower() not in DECODED_DROPS]
        held = bytearray()
        written = 0
        said_at = time.monotonic()
        for chunk in response.iter_bytes(CHUNK_BYTES):
            if call.max_bytes is not None and len(held) + written + len(chunk) > call.max_bytes:
                return {"failed": RelayFailure.TOO_LARGE, "message": f"the body is over {call.max_bytes} bytes"}
            if written == 0 and len(held) + len(chunk) <= INLINE_BYTES:
                held += chunk
                continue
            if call.sink_fd is None:
                return {"failed": RelayFailure.TOO_LARGE, "message": "a body over 512 KiB needs a body_sink"}
            if held:
                written += _write_all(call.sink_fd, bytes(held), written)
                held = bytearray()
            written += _write_all(call.sink_fd, chunk, written)
            if time.monotonic() - said_at >= PROGRESS_EVERY_S:
                said_at = time.monotonic()
                if not progress(written):
                    return {"failed": RelayFailure.OTHER, "message": "the caller is gone"}
        answer = {"status": response.status_code, "headers": headers, "http_version": response.http_version}
        if written:
            answer["body_in_sink"] = written
        else:
            body = bytes(held)
            answer["body"] = base64.b64encode(body).decode("ascii")
            self.targets.record_answer(call.method, call.url, response.status_code,
                                       response.headers.get("content-type", ""), body)
        return answer

    def _count(self, what: str) -> None:
        with self._lock:
            setattr(self, what, getattr(self, what) + 1)

    # -- clients -------------------------------------------------------------

    def _take_client(self, env: dict):
        """The kept-alive client for `env`'s proxies and CAs (the caller's; a fenced caller's are this
        service's own, set by `SdkMethods.call_api`), counted as in use until `_release_client`."""
        import httpx

        key = (*sorted(env.items()), get_server_cas(env))  # a CA saved since: a new client
        with self._lock:
            entry = self._clients.get(key)
            if entry is not None:
                entry[1] += 1
                return key, entry[0]
        client = make_client(env, httpx.Limits(max_connections=100, max_keepalive_connections=20,
                                                keepalive_expiry=60.0))
        evicted = []
        with self._lock:
            entry = self._clients.get(key)
            if entry is None:
                entry = self._clients[key] = [client, 0]
            else:
                evicted.append(client)  # another thread built one meanwhile: its wins
            entry[1] += 1
            for other_key in list(self._clients):
                if len(self._clients) <= MAX_CLIENTS:
                    break
                other = self._clients[other_key]
                if other_key != key and other[1] == 0:
                    evicted.append(self._clients.pop(other_key)[0])
        for old in evicted:
            old.close()
        return key, entry[0]

    def _release_client(self, key: tuple) -> None:
        with self._lock:
            entry = self._clients.get(key)
            if entry is not None:
                entry[1] = max(0, entry[1] - 1)


def _warm_up() -> None:
    """certifi's bundle read once (`tls.keep_certifi_bundle`), first, then `WARM_MODULES`, then one client made and
    closed (httpx imports its transport's code, httpcore, h11 and anyio, only then): a client set up later for a new
    caller's network settings never reads or imports from a venv on a home that stopped answering (cluster smoke S6)."""
    import httpx

    from probe.foundation.tls.tls import keep_certifi_bundle

    from .upstream import make_client

    keep_certifi_bundle()
    for name in WARM_MODULES:
        importlib.import_module(name)
    make_client({}, httpx.Limits()).close()


def _write_all(fd: int, data: bytes, offset: int) -> int:
    """`data` at `offset` of the caller's file, by `pwrite` until it is all there (L1)."""
    done = 0
    view = memoryview(data)
    while done < len(data):
        done += os.pwrite(fd, view[done:], offset + done)
    return done


def _read_file(body: FileBody) -> Iterator[bytes]:
    """`body`'s bytes, by `pread`: the caller's file offset never moves."""
    done = 0
    while done < body.length:
        chunk = os.pread(body.fd, min(CHUNK_BYTES, body.length - done), body.offset + done)
        if not chunk:
            break  # it shrank: short, and the length the caller declared fails the request
        done += len(chunk)
        yield chunk

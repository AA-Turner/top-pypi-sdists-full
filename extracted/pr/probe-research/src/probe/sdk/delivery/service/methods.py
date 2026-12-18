"""SdkMethods: the methods a training process's SDK asks of a Probe service (plan D8-D11, D20, D21):
`outbox.drain`, `box.watch`, `telemetry.send`, `api.call`, `files.hash`, `credentials.hold`. One copy
(plan D28): the delivery service (`service.py`) and the machine service
(`service/server/handlers/background.py`) both serve these."""

from __future__ import annotations

import asyncio
import concurrent.futures
import functools
import threading
import time
from collections.abc import Awaitable, Callable

from probe.foundation.service_api.env import CALLER_FENCED_ENV, drop_fence_endpoint_names, is_fence_endpoint_name
from probe.foundation.service_api.params import need_background, need_telemetry
from probe.foundation.service_api.vocabularies import BackgroundRefusal, RelayFailure
from probe.foundation.service_api.wire import API_PROGRESS_TOPIC, Method, RequestTimeout, event

from . import callers
from .background.background import BackgroundHost
from .connection import Connection
from .fds import FdHandoff, close_fds
from .own_thread import read_late, start_on_own_thread

#: `outbox.drain` / `box.watch` checks and child starts (a stat, a fork) on their own threads, at
#: most this many taken in at once, and what a caller is answered within.
BACKGROUND_THREADS = 2
MAX_PENDING_BACKGROUND = 8
BACKGROUND_WAIT_S = 2.0
#: `files.hash`: what its answer may take past the job's own deadline (a queue and a child's start).
HASH_ANSWER_MARGIN_S = 30.0
#: A request's short check off the loop (a /proc read, a config read, a key's hash), at most (D6).
CHECK_WAIT_S = 10.0
#: `api.call`: past its own four timeouts, how long a call's answer may still be silent (no progress) before
#: its handler answers out of time and lets go (memory-leak audit B4); the relay's thread ends it on its own.
CALL_ANSWER_MARGIN_S = 30.0
#: `api.call`: a call still queued this long before its handler's silence limit never goes out (`expired`).
EXPIRE_MARGIN_S = 1.0
#: `api.call`: an upload's body is allowed this slow, as the SDK's own wait allows it (`transport/relay.py`).
SLOWEST_UPLOAD_BPS = 256 * 1024
#: The variable whose address the stored login follows (`settings.resolve`, plan D10).
BASE_URL_ENV = "PROBE_BASE_URL"
#: The keys a drain sends with (`settings.resolve`): only these make a request "bring its own".
OWN_KEYS = ("PROBE_TOKEN", "PROBE_INGEST_TOKEN")
#: The methods `SdkMethods` answers.
SDK_METHODS = frozenset({
    Method.OUTBOX_DRAIN, Method.BOX_WATCH, Method.TELEMETRY_SEND, Method.API_CALL, Method.FILES_HASH,
    Method.CREDENTIALS_HOLD,
})


class SdkMethods:
    """The SDK's methods over one service's background host, relay and hashing pool. `is_fenced(pid)`
    decides whether a caller reaches only the API and its storage (plan D25)."""

    def __init__(
        self, *, log: Callable[[str], None], is_fenced: Callable[[int | None], bool] = callers.is_confined,
        incident: Callable[..., None] = lambda *args, **kwargs: None, consent_names: tuple = (),
    ) -> None:
        self.log = log
        self.is_fenced = is_fenced
        #: Drainer and box watcher children, client telemetry (plan Q5).
        self.background = BackgroundHost(log=log, incident=incident, consent_names=consent_names)
        #: `api.call` (plan D10) and `files.hash` (D20, D24): built at their first request.
        self._relay = None
        self._relay_built: concurrent.futures.Future | None = None
        #: The relay's build holds this, never `_lock` (the loop takes that one: a build importing from a home that
        #: stopped answering would hold every request).
        self._relay_lock = threading.Lock()
        self._hashing = None
        self._lock = threading.Lock()
        self._starts: concurrent.futures.ThreadPoolExecutor | None = None
        self._slots = threading.BoundedSemaphore(MAX_PENDING_BACKGROUND)
        #: The service is on its way out: no drain or watcher starts.
        self.is_stopping = False

    def get_handlers(self) -> dict[str, Callable[[Connection, dict], Awaitable[dict]]]:
        return {
            Method.OUTBOX_DRAIN: self.drain_outbox,
            Method.BOX_WATCH: self.watch_box,
            Method.TELEMETRY_SEND: self.send_telemetry,
            Method.API_CALL: self.call_api,
            Method.FILES_HASH: self.hash_files,
            Method.CREDENTIALS_HOLD: self.hold_credentials,
        }

    @property
    def relay(self):
        """`api.call`'s HTTP sender, built at the first request (off the service's start path); a delivery service
        builds it as it starts (`start_relay`). Blocking (imports): never the loop."""
        from .relay import Relay  # noqa: PLC0415 -- off the start path

        with self._relay_lock:
            if self._relay is None:
                self._relay = Relay(log=self.log)
            return self._relay

    def start_relay(self) -> concurrent.futures.Future:
        """The relay's one build, on a thread of its own (it imports from a home that may have stopped answering:
        S6): every call waits on this future, never a thread of its own. A failed build is tried again."""
        with self._lock:
            if self._relay_built is None:
                built = concurrent.futures.Future()
                # Started, then published: a thread that would not start (a thread limit) leaves none to wait on.
                threading.Thread(target=self._build_relay, args=(built,), name="probe-relay-build", daemon=True).start()
                self._relay_built = built
            return self._relay_built

    def _build_relay(self, built: concurrent.futures.Future) -> None:
        try:
            built.set_result(self.relay)
        except BaseException as exc:  # noqa: BLE001 -- the waiting calls raise it; the next call builds again
            with self._lock:
                self._relay_built = None
            built.set_exception(exc)

    @property
    def hashing(self):
        """`files.hash`'s niced children, built at the first request (`_make_hash_job`, on a thread)."""
        from .hashing import HashPool  # noqa: PLC0415 -- off the start path; never under `_lock`, which the loop takes

        with self._lock:
            if self._hashing is None:
                self._hashing = HashPool(log=self.log)
            return self._hashing

    def _make_hash_job(self, parameters: dict, handoff: FdHandoff):
        """`files.hash`'s checked job and the pool: blocking (imports, fstat), a thread. The job owns the fds."""
        fds = handoff.take()
        try:
            from .hashing import need_files_hash  # noqa: PLC0415 -- off the start path

            hashing = self.hashing
        except BaseException:
            close_fds(fds)
            raise
        return need_files_hash(parameters, fds), hashing

    # -- the methods ------------------------------------------------------------------------

    async def drain_outbox(self, connection: Connection, parameters: dict) -> dict:
        """`outbox.drain` (plan D8): this service's own drain of the outbox folder `dir`, as its
        child. `{accepted: true, state}` (started, or a drain of it runs), else `{accepted: false,
        reason}`: the journal waits for the next ask."""
        return await self.start_background(
            connection, _strip_service_marks(need_background(parameters, directory=True)), self.background.drain)

    async def watch_box(self, connection: Connection, parameters: dict) -> dict:
        """`box.watch` (plan Q5): this box's watcher (`probe.sdk.run.watcher`), likewise."""
        return await self.start_background(
            connection, _strip_service_marks(need_background(parameters, directory=False)),
            self.background.watch_box)

    async def send_telemetry(self, connection: Connection, parameters: dict) -> dict:
        """`telemetry.send` (plan D10): one batch the caller built, POSTed from the service's
        telemetry thread, the only way a client's telemetry goes out. `confirm: true`: POSTed
        before the answer, which says `sent` only after PostHog's 2xx (C4)."""
        entries, batch_id = need_telemetry(parameters)
        if parameters.get("confirm") is True:
            return await _check(self.background.post_telemetry, entries, batch_id)
        return self.background.send_telemetry(entries, batch_id)

    async def hold_credentials(self, connection: Connection, parameters: dict) -> dict:
        """`credentials.hold` (plan D21): an in-code key, held in memory for its queue's drains
        (`{fingerprint, env}`); `{held: true}`. Checked on a thread (the fingerprint's hash)."""
        from .background.credentials import need_credentials

        fingerprint, env = await _check(need_credentials, parameters)
        url = env.get("PROBE_BASE_URL")
        if url and await _is_caller_fenced(self._check_fenced, connection) \
                and not await _check(callers.is_known_endpoint, url, {}, unread=False):
            # A fenced caller's key goes only where this machine's config sends its own (D26, M1): a
            # key it read from that config, held with an address of its own, would leave the fence.
            from probe.foundation.service_api.wire import invalid_params

            raise invalid_params("a sandboxed caller may hold a key only for this machine's Probe server")
        self.background.credentials.hold(fingerprint, env)
        return {"held": True}

    async def call_api(self, connection: Connection, parameters: dict) -> dict:
        """`api.call` (plan D10): send the HTTP request a training process packaged, on the relay's
        own threads, and answer with the response. A fenced caller reaches only the API and its
        storage (D25). While a body streams into the caller's file, `api.progress` events keep it
        waiting; a caller gone stops the stream. A held stream (`stream: true`, the live events' SSE) is
        answered at its headers and its body goes on into the caller's socket (`relay/streams.py`)."""
        built = self.start_relay()
        if not built.done():  # the relay's module is imported by its build: never on the loop
            wait_s = CALL_ANSWER_MARGIN_S if connection.expires_at is None else connection.expires_at - time.monotonic()
            try:
                await asyncio.wait_for(asyncio.shield(asyncio.wrap_future(built)), max(wait_s, 0.0))
            except (asyncio.TimeoutError, TimeoutError):  # its fds: closed by `DeliveryService.dispatch`
                return {"failed": RelayFailure.TIMEOUT, "message": "the Probe service's relay did not start in time"}
        relay = built.result()
        # Checked on a thread: an open file's fstat may wait on its NFS server (S6); a check past its time closes them.
        handoff = FdHandoff(connection.take_fds())
        try:
            call = await _check(_make_api_call, parameters, handoff, late=_close_late)
        finally:
            close_fds(handoff.take())  # what no check took (past its time, or not started)
        try:  # its fds are this call's from here: closed by the relay once submitted, here before that
            call.caller_pid = connection.peer_pid
            call.is_fenced = await _is_caller_fenced(self._check_fenced, connection)
            if call.is_fenced:
                call.env = {**drop_fence_endpoint_names(call.env), **get_network_env()}  # H-2: this service's own
            silent_s = get_silent_limit(call)
        except BaseException:
            call.close()
            raise
        # Still queued once its answer would be out of time, it never goes out (`expired`): a caller answered
        # `timeout` below never sees its call sent after that (a margin for the two clocks' reads).
        queued_until = time.monotonic() + max(silent_s - EXPIRE_MARGIN_S, 0.0)
        call.expires_at = min(moment for moment in (call.expires_at, connection.expires_at, queued_until)
                              if moment is not None)
        loop = asyncio.get_running_loop()
        request_id = connection.request_id
        heard = [time.monotonic()]  # when the relay last reported progress (its thread writes it)

        def report_progress(done: int) -> bool:
            if connection.is_gone():
                return False
            heard[0] = time.monotonic()
            message = event(API_PROGRESS_TOPIC, {"id": request_id, "bytes": done})
            loop.call_soon_threadsafe(connection.send_nowait, message)
            return True

        future = asyncio.wrap_future(relay.submit(call, report_progress))
        # A deadline, never a cancel (D6): a call past it is the relay thread's to end; its slot goes back then.
        while not future.done():
            left = heard[0] + silent_s - time.monotonic()
            if left <= 0:
                future.add_done_callback(read_late)
                return {"failed": RelayFailure.TIMEOUT, "message": "the Probe service got no answer in time"}
            await asyncio.wait({future}, timeout=left)
        return future.result()

    async def hash_files(self, connection: Connection, parameters: dict) -> dict:
        """`files.hash` (plan D20, D24): hash the files a training process opened, in this service's
        niced hashing children (at most 2 a machine, the rest queued), within the job's own deadline
        and a margin for its answer."""
        # Its module and pool loaded and its files checked on a thread (a venv or a file in a home that stopped
        # answering holds an import or an fstat: S6); not done by CHECK_WAIT_S, busy, and its fds closed.
        handoff = FdHandoff(connection.take_fds())
        try:
            job, hashing = await _check(self._make_hash_job, parameters, handoff, late=lambda made: _close_late(made[0]))
        finally:
            close_fds(handoff.take())  # what no check took (past its time, or not started)
        wait = max(0.0, job.deadline - time.monotonic()) + HASH_ANSWER_MARGIN_S
        try:
            return await asyncio.wait_for(asyncio.wrap_future(hashing.submit(job)), wait)
        except (asyncio.TimeoutError, TimeoutError):
            return {"expired": True}

    # -- the service's view ---------------------------------------------------------------------

    def public(self) -> dict:
        """`service.status`'s parts: the background host's, the relay's and the hashing pool's."""
        return {
            "background": self.background.public(),
            "relay": self._relay.public() if self._relay is not None else None,
            "hashing": self._hashing.public() if self._hashing is not None else None,
        }

    def count_in_flight(self) -> int:
        """`api.call`s and `files.hash` jobs taken and not answered, and telemetry batches queued."""
        count = self.background.public()["telemetry"]["queued"]
        if self._relay is not None:
            count += self._relay.count_in_flight()
        if self._hashing is not None:
            count += self._hashing.count_in_flight()
        return count

    def close(self, flush_s: float = 0.0) -> None:
        """No new work; the telemetry taken is sent for up to `flush_s`. Blocks: call it on a thread."""
        self.is_stopping = True
        if self._starts is not None:
            self._starts.shutdown(wait=False, cancel_futures=True)
        for part in (self._relay, self._hashing):
            if part is not None:
                try:
                    part.close()
                except Exception:  # noqa: BLE001 -- the callers fail open
                    pass
        self.background.close(flush_s)

    # -- inside ---------------------------------------------------------------------------------

    def _check_fenced(self, pid: int | None) -> bool:
        try:
            return self.is_fenced(pid)
        except Exception:  # noqa: BLE001 -- unknown counts as fenced
            return True

    async def start_background(self, connection: Connection, request: dict, start: Callable[[dict], dict]) -> dict:
        """`start(request)` on a thread. A fenced caller's endpoint settings are dropped first (H-2:
        the child uses this service's own). Refused when its `PROBE_BASE_URL` is one the stored login
        may not go to and it brings no key of its own (D10, D26: the stored login follows that
        variable). An answer not ready within BACKGROUND_WAIT_S reads `busy`; the start still
        completes, and the next ask meets its lease."""
        if self.is_stopping:
            return {"accepted": False, "reason": BackgroundRefusal.STOPPING}
        pid = connection.peer_pid
        if request["env"].get(CALLER_FENCED_ENV) != "1" and await _check(self._check_fenced, pid, unread=True):
            # D31: a sandboxed caller's drain or box watch is not served in this release (its journal
            # waits; `finish()` names `probe outbox drain` from an unsandboxed shell). A request the
            # machine service already fenced (`CALLER_FENCED_ENV`, its own) is its own.
            return {"accepted": False, "reason": BackgroundRefusal.SANDBOXED}

        def run_checked() -> dict:
            try:
                checked = request
                if request["env"].get(CALLER_FENCED_ENV) != "1" and self._check_fenced(pid):
                    checked = {**request, "env": {**drop_fence_endpoint_names(request["env"]), **get_network_env()}}
                # Every fenced child, whatever key it holds (D-N1-11): its key would go to that address too.
                is_fenced_child = checked["env"].get(CALLER_FENCED_ENV) == "1"
                if (is_fenced_child or not has_own_key(checked["env"])) and not is_base_url_allowed(checked["env"]):
                    return {"accepted": False, "reason": BackgroundRefusal.UNKNOWN_ENDPOINT}
                return start(checked)
            finally:
                self._slots.release()

        if not self._slots.acquire(blocking=False):
            return {"accepted": False, "reason": BackgroundRefusal.BUSY}
        with self._lock:
            if self._starts is None:
                self._starts = concurrent.futures.ThreadPoolExecutor(BACKGROUND_THREADS,
                                                                      thread_name_prefix="probe-background")
        try:
            future = asyncio.get_running_loop().run_in_executor(self._starts, run_checked)
        except RuntimeError:  # shut down meanwhile
            self._slots.release()
            return {"accepted": False, "reason": BackgroundRefusal.STOPPING}
        try:
            return await asyncio.wait_for(asyncio.shield(future), BACKGROUND_WAIT_S)
        except (asyncio.TimeoutError, TimeoutError):
            return {"accepted": False, "reason": BackgroundRefusal.BUSY}


_RAISE = object()


async def _check(check: Callable, *args, unread: object = _RAISE, late: Callable | None = None):
    """`check(*args)` on a daemon thread of its own by CHECK_WAIT_S (D6; a home that stopped answering holds only that
    thread, S6): past it `unread` (a fence check reads fenced, as an unknown does), or RequestTimeout (answered BUSY);
    a check that ends after that hands its value to `late`. Never cancelled; it ends on its own. Not started (too many
    still out), it is answered as one past its time."""
    future = start_on_own_thread(check, *args, name="probe-check")
    done: set = set()
    if future is not None:
        try:
            done, _ = await asyncio.wait({future}, timeout=CHECK_WAIT_S)
        except asyncio.CancelledError:  # its caller hung up: what it makes is still closed
            future.add_done_callback(read_late if late is None else functools.partial(_hand_late, late))
            raise
    if done:
        return future.result()
    if future is not None:
        future.add_done_callback(read_late if late is None else functools.partial(_hand_late, late))
    if unread is _RAISE:
        raise RequestTimeout(f"{getattr(check, '__qualname__', check)}: not done within {CHECK_WAIT_S:g}s")
    return unread


def _make_api_call(parameters: dict, handoff: FdHandoff):
    """`api.call`'s checked call (its fds' fstat): a thread. The call owns the fds (closed on a refusal too)."""
    from .relay import need_api_call  # noqa: PLC0415 -- loaded with the relay, built before this

    return need_api_call(parameters, handoff.take())


def _close_late(owner) -> None:
    """What a check made after its caller gave up (a job, a call): its fds closed."""
    owner.close()


def get_silent_limit(call) -> float:
    """How long `api.call`'s answer may be silent: its four timeouts, its upload and a margin."""
    from .relay.upstream import get_timeout_parts

    body = call.file_body.length if call.file_body is not None else len(call.body or b"")
    return sum(get_timeout_parts(call.timeout).values()) + body / SLOWEST_UPLOAD_BPS + CALL_ANSWER_MARGIN_S


def _hand_late(late: Callable, future: asyncio.Future) -> None:
    """A check's value nobody waits for: to `late` (what it owns, closed there)."""
    if not future.cancelled() and future.exception() is None:
        late(future.result())


def has_own_key(env: dict) -> bool:
    """The request brings a key of its own, which its drain sends instead of the stored login
    (a stored key never goes to an address it was not stored for, D26)."""
    return any(env.get(name) for name in OWN_KEYS)


def is_base_url_allowed(env: dict) -> bool:
    """May a drainer run with `env`'s PROBE_BASE_URL (plan D10: the stored login follows it)?
    Unset, or https and an endpoint that login may go to (`callers.is_known_endpoint`). Blocking
    (reads the CLI config): a thread."""
    url = env.get(BASE_URL_ENV) or None  # empty is unset, as `config.resolve` reads it
    return url is None or (url.startswith("https://") and callers.is_known_endpoint(url, env))


def get_network_env() -> dict:
    """This service's own proxies, CA files, config path and API (`env.is_fence_endpoint_name`): what
    a fenced caller's call or child uses instead of the caller's (H-2). A delivery service has them
    from the SDK that started it (`handoff.ensure_service`'s starter env); a machine service from
    its own start."""
    import os

    return {name: value for name, value in os.environ.items() if is_fence_endpoint_name(name)}


async def _is_caller_fenced(check_fenced: Callable[[int | None], bool], connection: Connection) -> bool:
    """Is `connection`'s caller fenced: its connection says so (a drop folder request's always does, N1-3; a
    sandbox on macOS shows in no process field), else `check_fenced(pid)`, off the loop."""
    if getattr(connection, "is_fenced", None) is True:
        return True
    return await _check(check_fenced, connection.peer_pid, unread=True)


def _strip_service_marks(request: dict) -> dict:
    """A caller's request with no mark only a service sets (`CALLER_FENCED_ENV`: a request the machine
    service already fenced, handed to `start_background` by its own handler): a caller can never say
    it was fenced already and skip the sandbox refusal or the network-settings rule (#4287 review)."""
    return {**request, "env": {name: value for name, value in request["env"].items() if name != CALLER_FENCED_ENV}}

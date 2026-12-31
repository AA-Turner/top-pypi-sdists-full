"""The SDK's one door to the Probe service (plan D9, D10): start one where none runs, then send it a
request, open files too. No local path and no quiet periods: no service means `ServiceUnavailable`,
and the caller's work waits on disk (the journal) or fails open into it. DESIGN.md (service_api)."""

from __future__ import annotations

import contextlib
import logging
import os
import re
import socket
import sys
import threading
import time
import uuid

# The outbox roots a machine service drains besides its own live in `outbox_root.job_roots` (stdlib only): the
# service reads them without loading this door (~0.14 MB of RSS). Re-exported for the SDK's callers.
from probe.foundation.outbox_root.job_roots import (  # noqa: F401
    OWN_FALLBACK_ROOT_NAME, OWN_ROOT_NAME, RECORDED_ROOTS_DIRNAME, get_job_outbox_roots, get_recorded_outbox_roots,
    record_outbox_root,
)
from probe.foundation.signal_safe import SignalSafeEvent
from .vocabularies import FENCED_SDK_METHODS, Cap

#: What a start waits for the new service to answer (a cold start is 0.3 to 1 s).
START_WAIT_S = 5.0
#: Why a job's start (`_connect`) gave up: it runs off its thread, and the home did not answer within its bound.
HOME_NOT_ANSWERING = "the Probe folder in the home did not answer"
#: One request's answer, at most, unless the caller names its own (`api.call` names its own).
REQUEST_TIMEOUT_S = 30.0
#: `telemetry.send`'s answer, at most: the analytics sender's own exit flush is 3.5 s.
TELEMETRY_TIMEOUT_S = 2.0
#: A `confirm` batch's answer, at most: the service POSTs it first (`core.SEND_TIMEOUT`, 3 s per read).
TELEMETRY_CONFIRM_TIMEOUT_S = 8.0
#: The keep-alive connection, gone (the service stopped), connects again after this.
HOLD_RETRY_S = 5.0
_log = logging.getLogger(__name__)

#: The hello cap of a machine service that serves `FENCED_SDK_METHODS` to a fenced caller that drains
#: itself (`Cap.SDK_FENCED`).
SDK_FENCED_CAP = Cap.SDK_FENCED
#: An interpreter's file name (`python3.12`, `pypy3`, `python3.13t`); an embedded Python's
#: `sys.executable` is its host's (blender, kit, uwsgi), which cannot run a service.
_PYTHON_NAME = re.compile(r"(python|pypy)[0-9.]*[a-z]?(\.exe)?", re.IGNORECASE)

#: What the SDK relies on (plan D8, D10, D20): a service whose hello lacks one is older than it.
SDK_CAPS = ("outbox.journal.v1", "sdk.relay.v1")
#: The methods an older service cannot serve as this SDK sends them: retried on its own service.
NEEDS_SDK_CAPS = frozenset({"api.call", "files.hash", "credentials.hold", "outbox.drain"})
#: A held stream (`api.call` with `stream: true`) needs these too: a service without them refuses its socket.
STREAM_CAPS = (*SDK_CAPS, "sdk.relay.stream.v1")
#: A service that does not answer a request's hello within this is wedged (a live one answers in
#: milliseconds, whatever its HTTP waits on): the request costs this one budget, and this process
#: asks no service for SILENT_BACKOFF_S after (its writes wait on disk meanwhile).
HELLO_WAIT_S = 2.0
#: A service that came up during an attempt's wait for its start, with less than this of the attempt left, is not
#: asked: nothing is written, so the caller may send it again with a fresh timeout (a hello needs its whole wait).
MIN_SEND_BUDGET_S = HELLO_WAIT_S
SILENT_BACKOFF_S = 30.0


class ServiceUnavailable(ConnectionError):
    """No service answered, even after a start; `outcome` is `ensure`'s (`start.Ensured`). `is_sent`: the request
    was already written to a service that took the connection (its hello went unanswered), so that service may still
    run it: never "not sent", which a caller may replay anywhere (D13 d, H6)."""

    def __init__(self, outcome: str, detail: str = "", *, is_sent: bool = False) -> None:
        super().__init__(f"the Probe service is not running here ({outcome}){': ' + detail if detail else ''}")
        self.outcome = outcome
        self.is_sent = is_sent


#: Why no service took an SDK request, when the machine service refused this process as sandboxed (T2b).
SANDBOXED_REFUSAL = "the Probe service on this machine refused this job as sandboxed"


def explain_not_served(error: BaseException) -> str:
    """Why no Probe service took a request that raised ``error``, as a person reads it (T2b, D1 = A): the start
    outcome behind `ServiceUnavailable`, a sandboxed refusal, or the error itself. Never raises."""
    from . import start
    from .service_api import ServiceError

    if isinstance(error, ServiceUnavailable):
        outcome = str(error.outcome)
        if outcome == start.Ensured.UNAVAILABLE:
            return _explain_unavailable()
        if outcome.startswith(f"{start.Ensured.UNAVAILABLE}: "):
            return f"starting one failed ({outcome.split(': ', 1)[1]})"
        return {
            start.Ensured.UNINSTALLING: "Probe is being uninstalled on this computer, so none is started",
            start.Ensured.BACKOFF: "one failed to start several times in a row here, so none is started for a while",
            start.Ensured.OLDER: "the one here is older than this SDK, and one of its own did not answer",
            start.Ensured.STARTING: "one was started but did not answer in time",
            start.Ensured.SPAWNED: "one was started but did not answer in time",
            "silent": "the one here did not answer",  # `_connect`'s own outcomes
        }.get(outcome, f"none answered ({outcome})")
    if _is_sandboxed_refusal(error):
        return SANDBOXED_REFUSAL
    if isinstance(error, ServiceError):
        return f"the Probe service here refused it ({error})"
    return f"the Probe service here could not be reached ({type(error).__name__}: {error})"


def _explain_unavailable() -> str:
    """`start.Ensured.UNAVAILABLE`, told apart in `start.ensure`'s order."""
    from . import start

    try:
        if start.is_retired():
            return "Probe refused this machine's login for good, so none is started (`probe login` again)"
        if os.environ.get(start.SERVICE_START_ENV) == "never":
            return f"{start.SERVICE_START_ENV}=never is set, so none is started"
        if not find_sdk_python():
            return "there is no Python interpreter here to start one with"
    except Exception:  # noqa: BLE001 -- the plain reason below
        pass
    return "none could be started here"


_lock = threading.RLock()
#: The last `service.hello` answer: its `caps` and `outbox_journals`.
_hello: dict = {}
#: The keep-alive thread (`hold_open`), and whether it should run.
_holder: threading.Thread | None = None


def _reset_after_fork() -> None:
    # A lock held at a fork (a DataLoader worker) stays held in the child; the holder thread is the
    # parent's and is not running here (nor is its connection this process's to close).
    global _lock, _check_lock, _holder, _drain_hello_lock
    _lock = threading.RLock()
    _check_lock = threading.RLock()
    _drain_hello_lock = threading.RLock()
    _holder = None
    _held_connection.clear()


if hasattr(os, "register_at_fork"):  # POSIX only
    os.register_at_fork(after_in_child=_reset_after_fork)


def version() -> str:
    try:
        from probe.foundation.version.version import VERSION

        return str(VERSION)
    except Exception:  # noqa: BLE001
        return "unknown"


def cwd() -> str | None:
    try:
        return os.getcwd()
    except OSError:  # deleted under us: the service's default folder
        return None


def runtime_env() -> dict:
    """This process's settings as a service child needs them (`env.runtime_env_name`): where config
    and the outbox are, PROBE_* settings, proxies and CAs. Values a request cannot carry are left out.
    An empty PROBE_BASE_URL is unset, as `config.resolve` reads it."""
    from probe.foundation.service_api.env import MAX_HOOK_ENV, MAX_HOOK_ENV_VALUE, get_max_value, runtime_env_name

    env = {}
    for name, value in os.environ.items():
        if not runtime_env_name(name) or (name == "PROBE_BASE_URL" and not value):
            continue
        if len(value) <= get_max_value(name, MAX_HOOK_ENV_VALUE) and "\0" not in value:
            env[name] = value
    return dict(sorted(env.items())[:MAX_HOOK_ENV])


def credential_env(environ=None) -> dict:
    """The Probe credentials this process holds in its environment (`env.CREDENTIAL_ENV`): they
    travel with a request over the 0600 socket and live in that child's memory only (plan D11)."""
    from probe.foundation.service_api.env import CREDENTIAL_ENV

    source = os.environ if environ is None else environ
    return {name: source[name] for name in sorted(CREDENTIAL_ENV) if source.get(name)}


def is_under_service() -> bool:
    """This process is the Probe service or one it runs (`paths.SERVICE_ROLE_ENV`): it sends its own
    HTTP and telemetry; every other process sends them through the service (plan D10)."""
    from .paths import SERVICE_ROLE_ENV

    return bool(os.environ.get(SERVICE_ROLE_ENV))


def env_credential() -> bool:
    """Whether this process's environment holds a Probe credential."""
    return bool(credential_env())


# -- starting the service ----------------------------------------------------------------


def prepare_state_root(outbox_root: str | os.PathLike | None = None) -> None:
    """Where no client can write the service's default folder (a read-only home in a container), the state root moves
    under the outbox root, which the SDK writes anyway (plan D9 task 21): this process's root (`paths.set_root`, never
    `os.environ` from a thread), which the service it starts gets as PROBE_SERVICE_ROOT."""
    from . import paths

    if os.environ.get(paths.SERVICE_ROOT_ENV) or paths.get_root_override():
        return
    try:
        paths.ensure_dirs()
        return
    except OSError:
        pass
    if outbox_root is None:
        from probe.foundation.outbox_root import ensure_private_fallback_root, get_outbox_place

        place = get_outbox_place()  # NO_HOME, LOCAL: the plain private root, never the outbox's roomy one (F3)
        outbox_root = ensure_private_fallback_root() if place.placement.is_private else place.root
        if not _is_writable(outbox_root):
            outbox_root = ensure_private_fallback_root()
    paths.set_root(os.path.join(str(outbox_root), paths.FALLBACK_ROOT_NAME))


def _is_writable(folder) -> bool:
    """`folder` takes a new file (made, then removed: `os.access` and `mkdir(exist_ok)` both say
    yes on a read-only mount, M2)."""
    import tempfile

    try:
        os.makedirs(folder, mode=0o700, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, prefix=".probe-write-check-"):
            return True
    except OSError:
        return False


def is_older(hello: dict, needs: tuple = SDK_CAPS) -> bool:
    """The service that answered this hello lacks what this SDK relies on (`SDK_CAPS`, or what one call needs)."""
    caps = hello.get("caps") or []
    return not all(cap in caps for cap in needs)


def use_own_service(reason: str = "the Probe service on this machine is older than this SDK") -> bool:
    """The machine service cannot serve this SDK process (C1: it is older; T1: it would refuse it as sandboxed): this
    process uses a delivery service of its own under its own state root (`paths.set_root`, the D13 pattern;
    PROBE_SERVICE_ROOT for the service it starts), which its next request starts. One stderr line names `reason` and the
    folder. True when it switched now; False when it already uses one."""
    global _silent_until
    from probe.foundation.outbox_root import set_job_outbox_root

    from . import paths

    with _lock:
        if _own_root:
            return False
        root = get_own_root()
        _own_root.append(str(root))
        paths.set_root(str(root))
        _silent_until = 0.0  # the machine root's back-off, lifted with the switch: a later mark on the own root stands
        set_job_outbox_root(root)  # its writes follow it, unless a writer already picked a root (D12)
    with _drain_hello_lock:
        _drain_hello.clear()  # N1: the machine service's answer was not this one's; ask its own when asked
    _drop_held()  # the keep-alive moves to the new service with the next request
    with contextlib.suppress(Exception):
        sys.stderr.write(f"probe: {reason}; this process uses a Probe service of its own in {root}\n")
    return True


#: The own state root this process switched to (`use_own_service`), once.
_own_root: list = []


def get_own_root():
    """Where this process's own service lives: under the state dir, else (unwritable, or on a network
    filesystem, where two hosts would share one socket folder) under the private fallback root on local
    disk; per job (`_get_job_name`) inside a Slurm job or a pod, else nodes with one baked machine-id share it."""
    from probe.foundation.os_backend.filesystems import get_network_fstype

    from . import paths

    job = _get_job_name()
    root = paths.state_dir() / OWN_ROOT_NAME
    if not get_network_fstype(root):
        if _is_writable(root / job if job else root):
            return root / job if job else root
    from probe.foundation.outbox_root import ensure_private_fallback_root

    root = ensure_private_fallback_root() / OWN_FALLBACK_ROOT_NAME
    return root / job if job else root


def _get_job_name() -> str:
    """This job's folder name: `slurm-<job id>-<node>`, or `pod-<pod name>`; "" outside a job."""
    from probe.foundation.identity import get_environment

    return get_environment().job_name


_is_first_checked = False
_check_again_at = 0.0  #: undecided (no hello answer yet): no check asks again before this (monotonic)
#: Held for the whole check: a request racing `start_soon`'s thread waits for its answer.
_check_lock = threading.RLock()


def check_own_service_first() -> None:
    """OV1: before its first SDK request, an SDK process the machine service would refuse moves to a service of its
    own (`use_own_service`): one with no_new_privs (the Landlock doubt, `callers.is_landlock_possible`) unless the
    machine service counts it unfenced or serves it fenced (`SDK_FENCED_CAP`, D31, N1), and one holding its own
    PROBE_TOKEN where the machine's login is retired (`start.is_retired`: the mark is in the shared root, so on an
    NFS home one machine's revoke stops every node). Not under a PROBE_SERVICE_ROOT someone named. Once per process;
    with no hello answer (a back-off, a caller's deadline) it asks again once per SILENT_BACKOFF_S. Never raises."""
    global _is_first_checked, _check_again_at
    # `start_budget` too: `_connect` reads it on a write's thread, where an import could wait on a frozen home.
    from . import paths, start, start_budget, transports  # noqa: F401

    with transports.hold_by_deadline(_check_lock) as is_held:  # a second caller waits at most its own deadline
        if not is_held or _is_first_checked or _own_root or time.monotonic() < _check_again_at:
            return
        _is_first_checked = True
        if is_under_service() or os.environ.get(paths.SERVICE_ROOT_ENV):
            return
        try:
            if os.environ.get("PROBE_TOKEN") and start.is_retired():
                use_own_service("Probe refused this machine's login for good, and this job has its own PROBE_TOKEN")
            elif start._has_no_new_privs() and (served := _is_served_here()) is not True:  # noqa: SLF001
                _is_first_checked = served is False  # None, no answer yet: undecided, asked again in a while
                _check_again_at = time.monotonic() + SILENT_BACKOFF_S
                if _is_first_checked:
                    use_own_service("this process runs with no_new_privs, so the Probe service on this machine "
                                    "would refuse it as sandboxed")
        except Exception:  # noqa: BLE001 -- the request goes on as it would have; its refusal is the backstop
            pass


#: The machine service's answer to this process's hello saying `drains_itself` (N1): asked once, then kept.
_drain_hello: list = []
_drain_hello_lock = threading.RLock()


def is_fenced_sdk_served(api_url: str | None = None, *, should_keep_miss: bool = False) -> bool:
    """Is this process a sandboxed job the machine service serves (N1): its hello answer says `fenced` and `sdk_fenced`?
    Then this process sends its own queue (`pick_drainer`'s thread) and its every hello says `drains_itself` (D-N1-4).
    An answer is kept for the process, as its drainer is picked once (D1); a miss is asked again unless a client picked
    its drainer on it. No machine service, an older one, or a process under a service: False."""
    return _is_served_fenced(_get_drain_hello(api_url, should_keep_miss=should_keep_miss))


def _is_served_here() -> bool | None:
    """Does the machine service serve this process's SDK (not fenced there, or fenced and served)? None: unknown."""
    from .wire import HELLO_FENCED

    answer = _get_drain_hello(is_unknown_none=True)  # one ask: a miss is not kept, so a second call would ask again
    return None if answer is None else (answer.get(HELLO_FENCED) is False or _is_served_fenced(answer))


def _is_served_fenced(answer: dict) -> bool:
    """A hello answer that serves this process fenced: `fenced` and `sdk_fenced`, and through the drop folder
    `Cap.DROP_BODIES` too (N1-3: an older drop door would send a big body empty)."""
    from .vocabularies import Cap
    from .wire import HELLO_FENCED

    caps = answer.get("caps") or []
    return (answer.get(HELLO_FENCED) is True and SDK_FENCED_CAP in caps
            and (Cap.DROP_BODIES in caps or not _is_drop_picked()))


def _get_drain_hello(api_url: str | None = None, *, should_keep_miss: bool = False, is_unknown_none: bool = False):
    """The machine service's answer, kept once one answered; none (no service yet, a timeout) is asked again, unless
    `should_keep_miss`: a client picked its drainer on it, and a later answer must not make this process's hellos say
    `drains_itself` under that client's service drain. `api_url`: the API the first client sends to (its `base_url`,
    which may be no env's). `is_unknown_none`: an ask with no answer either way (it raised) is None, not kept."""
    with _drain_hello_lock:
        if not _drain_hello:
            if is_under_service():
                _drain_hello.append({})
            else:
                try:
                    answer = _ask_hello_draining_itself(api_url)
                except Exception:  # noqa: BLE001 -- unknown now: served as before N1, asked again later
                    if is_unknown_none:
                        return None
                    answer = None
                if answer is not None or should_keep_miss:
                    _drain_hello.append(answer or {})
        return _drain_hello[0] if _drain_hello else {}


def _ask_hello_draining_itself(api_url: str | None = None) -> dict | None:
    """The machine service's answer to a hello saying `drains_itself`: on its socket, else through the drop folder
    (N1-3). None: none answered in its whole wait (none there, none took it, a hung one). Raises when unknown."""
    from .transports.drop import DropTransport
    from .vocabularies import Client
    from .wire import Method, build_hello

    hello = build_hello(Client.SDK, version(), does_drain_itself=True, sends_to=api_url)
    root = _get_root()
    connection = _open_socket(0.5)
    if connection is None:
        if not _is_drop_picked():
            return None
        if time.monotonic() < _silent_until:
            raise ServiceUnavailable("silent", "no service is asked while one backs off")
        answer = DropTransport().ask_hello(hello, client=Client.SDK, client_version=version())
        if answer is None:  # nothing answered in its whole window (none took it, or a hung one): asked none a while
            _mark_silent(root)
    else:
        with connection:
            connection.sock.settimeout(HELLO_WAIT_S)
            try:
                answer = connection.call(Method.HELLO, hello)
            except TimeoutError:  # no answer in its whole wait: a hung service, as one not there
                return None
    if not isinstance(answer, dict):
        return None
    _note_answered(root, answer)  # an answered hello: a recovered service ends the back-off and the move (D13 d)
    return answer


# -- the drop folder (N1-3) --------------------------------------------------------------


def is_through_drop() -> bool:
    """Does this process reach the machine service through the drop folder: a sandbox refused it the socket at a
    connect (`transports`, picked once a process; an SDK client's first, `pick_drainer`'s hello)? Never for a
    service of this process's own (`_own_root`): the drop folder is the machine service's. A job due to move off a
    silent one (D13 d) moves first, so a call shaped for the drop folder never goes to its own socket. Asks nothing."""
    if _is_drop_picked():
        _is_moving_off_silent()
    return _is_drop_picked()


def is_body_file_served() -> bool:
    """Does the machine service this process last heard read a drop `api.call`'s body file (`Cap.DROP_BODIES`)?
    Its last hello's answer, else the drain hello's: one rolled back to an older service (0.863) would send the
    call with no body."""
    from .vocabularies import Cap

    answer = hello_answer() or _get_drain_hello()
    return Cap.DROP_BODIES in (answer.get("caps") or [])


def _is_drop_picked() -> bool:
    from .transports import DropTransport, get_transport

    return not _own_root and isinstance(get_transport(), DropTransport)


def _open_socket(timeout: float):
    """The machine service's socket (`service_api.Connection`), or None when none answers there. It picks this
    process's transport (`transports.set_transport`): the socket once it answered, the drop folder once a
    sandbox refused it (EPERM/EACCES), never a closed home. A service of this process's own is never picked for."""
    from . import paths
    from .service_api import Connection
    from .transports import FENCED_ERRNOS, DropTransport, SocketTransport, set_transport

    drop_dir = paths.get_drop_dir()  # named first: another thread may move the root while this one connects
    try:
        connection = Connection.open(timeout)
    except PermissionError as exc:
        # A private-folder check raises PermissionError too, with no errno: never read as fenced.
        if exc.errno in FENCED_ERRNOS and not _own_root and not paths.is_folder_closed(drop_dir):
            set_transport(DropTransport())
        return None
    except OSError:
        return None
    if not _own_root:
        set_transport(SocketTransport())
    return connection


def _open_drop(timeout: float):
    """A drop folder channel to the machine service; ServiceUnavailable when its folder is not there to use."""
    from .transports import DropTransport
    from .vocabularies import Client

    try:
        return DropTransport().connect(timeout, client=Client.SDK, client_version=version(), hello=_build_hello())
    except OSError as exc:
        raise ServiceUnavailable("drop_folder", f"its drop folder cannot be used: {exc}") from exc


def _call_on_drop(channel, method: str, parameters: dict, fds=()) -> object:
    """`call_on` through the drop folder: its hello and the request in one request file, no fds. A request no service
    took is a service not running (`ServiceUnavailable`); one untaken for DROP_TIMEOUT_S (`NotTaken.is_silent`) also
    stops this process asking any for SILENT_BACKOFF_S, as a silent socket does."""
    from . import paths
    from .transports import NotTaken
    from .transports.drop import DROP_BODIES_DIRNAME
    from .wire import Method

    channel.hello_parameters = _build_hello()
    channel.hello = {}  # this request's own answer only: a stale one never lifts a silence it found
    root = _get_root()
    sink = parameters.get("body_sink_file") if method == Method.API_CALL else None
    channel.progress_path = (os.path.join(paths.get_drop_dir(), DROP_BODIES_DIRNAME, sink)
                             if isinstance(sink, str) else None)
    try:
        return channel.call(method, parameters, fds)
    except ConnectionRefusedError as exc:
        if isinstance(exc, NotTaken) and exc.is_silent:  # how long it sat untaken, whoever's deadline withdrew it
            _mark_silent(root)
        raise ServiceUnavailable("silent", "no Probe service took its request in the drop folder") from None
    finally:
        if channel.hello:
            channel.hello_answer = channel.hello
            _note_answered(root, channel.hello)


def _does_drain_itself() -> bool:
    """This process's hellos say `drains_itself`: only once it was asked and is served so (never asks here)."""
    with _drain_hello_lock:
        is_asked = bool(_drain_hello)
    return is_asked and is_fenced_sdk_served()


def find_sdk_python() -> str:
    """The interpreter a delivery service runs on: this process's when it is a Python, else (an embedded one: Blender,
    Isaac Sim's kit, uWSGI; a relative `sys.executable`) the base interpreter, `<sys.prefix>/bin/python3`, then
    `/proc/self/exe`'s; none named like a Python: an absolute `sys.executable` as before (a renamed one); else ""."""
    candidates = (sys.executable, getattr(sys, "_base_executable", ""),
                  os.path.join(sys.prefix, "bin", "python3"), "/proc/self/exe")
    for candidate in candidates:
        if not candidate:
            continue
        path = os.path.realpath(candidate) if candidate == "/proc/self/exe" else candidate
        if (os.path.isabs(path) and _PYTHON_NAME.fullmatch(os.path.basename(path))
                and os.path.isfile(path) and os.access(path, os.X_OK)):
            return path
    return sys.executable if sys.executable and os.path.isabs(sys.executable) else ""


def ensure_service(*, wait: float = START_WAIT_S, outbox_root=None) -> str:
    """Make sure a service answers here, starting one when none does: this machine's CLI install's
    machine service where there is one (H-3), else a delivery service on this interpreter (plan D9,
    D28). `start.Ensured`'s RUNNING when one answers within `wait`, else why not. Never raises."""
    from .. import own_python
    from ..durable import removal
    from . import start
    from .env import is_fence_endpoint_name

    watched = removal.get_watched_folder()
    if removal.was_removed() or (watched is not None and removal.is_removed(watched)):
        # Probe was uninstalled under this process (a run that kept training): never a service again.
        return start.Ensured.UNINSTALLING
    try:
        prepare_state_root(outbox_root)
        own_python.repair_recorded_python()
        python = find_sdk_python()
        # Its `probe` may sit where `-I` cannot see it (`pip install --user`, PYTHONPATH), so its folder goes along
        # (H1); its proxies, CA files and config path too (H-2): a container behind an egress proxy, or with a company
        # CA, reaches the API through them; a fenced caller's calls use these, never its own.
        starter = {name: value for name, value in os.environ.items() if is_fence_endpoint_name(name)}
        # An own service writes where this job's SDK does (M-5), even one no client started (T1).
        api = _starter_api[0] if _starter_api else (os.environ.get("PROBE_BASE_URL") if _own_root else None)
        if api:
            starter.update({STARTER_API_ENV: api, "PROBE_BASE_URL": api})
        return start.ensure(wait=wait, sdk_python=python, package_dir=start.get_package_dir(),
                            starter_env=starter, is_private=bool(_own_root))
    except Exception as exc:  # noqa: BLE001 -- the caller's work waits on disk
        return f"{start.Ensured.UNAVAILABLE}: {type(exc).__name__}"


_is_start_asked = False
#: The API the SDK client that started this process's service writes to (`start_soon`), once.
_starter_api: list = []
#: `relay/targets.STARTER_API_ENV`, spelled here: the delivery service may reach it for a fenced caller.
STARTER_API_ENV = "PROBE_SERVICE_STARTER_API"


def start_soon(api_base: str | None = None) -> None:
    """Start the service on a thread of its own and hold it (an SDK client's start, plan D9): its
    first drain, relay or hash then finds it up, a SIGTERM's close included. Once per process.
    `api_base`: the API this client writes to (a delivery service started for it may reach it)."""
    global _is_start_asked
    with _lock:
        if api_base and not _starter_api:
            _starter_api.append(api_base.rstrip("/"))
        if _is_start_asked:
            return
        _is_start_asked = True

    def run() -> None:
        check_own_service_first()
        ensure_service()
        hold_open()

    try:
        threading.Thread(target=run, name="probe-service-start", daemon=True).start()
    except RuntimeError:  # interpreter shutting down
        pass


# -- one request -----------------------------------------------------------------------


#: Until when (monotonic) no service is asked: one was silent (`HELLO_WAIT_S`).
_silent_until = 0.0
#: Closes under way in this process (`closing`): a close always asks, whatever the back-off (M-1).
_closing_count = [0]


@contextlib.contextmanager
def mark_closing():
    """A run's close: its requests ask the service even while a silent one is backed off from."""
    with _lock:
        _closing_count[0] += 1
    try:
        yield
    finally:
        with _lock:
            _closing_count[0] -= 1


def _connect(timeout: float, should_start: bool):
    """A raw connection (no hello yet), starting the service when none answers and `start`; a drop folder
    channel (`transports.DropChannel`) once a sandbox refused this process the socket (N1-3), which the OS
    starts the service for (D19)."""
    from ..durable import home_look
    from . import paths, service_api, start, start_budget

    if _is_moving_off_silent():
        pass  # D13 d: moved, before anything goes to the silent service
    elif time.monotonic() < _silent_until and not _closing_count[0]:
        raise ServiceUnavailable("silent", "it did not answer lately")
    root = _get_root()
    if _is_drop_picked():
        return _open_drop(timeout)
    connection = _open_socket(min(timeout, 2.0))
    if connection is None and _is_drop_picked():
        return _open_drop(timeout)
    if connection is None and should_start:
        # It touches the home: on the service folder's helper (S6b), bound by `start.lock`'s wait, a look and its own.
        outcome = home_look.run_home_look(ensure_service, f"{start.Ensured.UNAVAILABLE}: {HOME_NOT_ANSWERING}",
                                          paths.state_dir() / paths.SERVICE_DIRNAME,
                                          bound=START_WAIT_S + start.START_LOCK_WAIT_S + 1.0)
        connection = service_api.connect(min(timeout, 2.0))
        if connection is None:
            waited_from = time.monotonic()
            connection = start_budget.wait_for_start(timeout)
            timeout = waited_from + timeout - time.monotonic()  # one budget: its wait came out of it
            if connection is not None and timeout < MIN_SEND_BUDGET_S:
                connection.close()  # nothing written: safe to send again
                raise ServiceUnavailable(outcome, "it came up with too little of this attempt left to ask it")
        if connection is None:
            raise ServiceUnavailable(outcome)
    if connection is None:
        raise ServiceUnavailable("not_started")
    connection.sock.settimeout(timeout)
    connection.root = root  # the root its silence, if any, is kept for (D13 c)
    return connection


def _is_moving_off_silent() -> bool:
    """`_move_off_silent` while the root this process uses went silent and no hello answered since, inside its
    back-off or past it (a job asking once a minute would otherwise meet the hung service at every request)."""
    return bool(_silent_until) and _move_off_silent()


def _move_off_silent() -> bool:
    """D13 d: inside a job (Slurm, a pod), an SDK process whose machine service did not answer moves to a service of
    its own at its next request, before any work goes there; the request that timed out is its caller's to retry,
    never replayed. Not under a named PROBE_SERVICE_ROOT. Outside a job the back-off stands: a desktop's service is
    supervised, and one slow moment must not move a notebook for good."""
    from . import paths

    if _own_root or not _is_start_asked or is_under_service() or os.environ.get(paths.SERVICE_ROOT_ENV):
        return False
    try:
        return bool(_get_job_name()) and use_own_service("the Probe service on this machine did not answer")
    except Exception:  # noqa: BLE001 -- unknown, or the move failed (its own folder): the back-off stands
        return False


def _build_hello(is_keepalive: bool = False) -> dict:
    from .vocabularies import Client
    from .wire import build_hello

    return build_hello(Client.SDK, version(), is_keepalive=is_keepalive,
                       does_drain_itself=_does_drain_itself())


def open_connection(*, timeout: float, should_start: bool = True, is_keepalive: bool = False):
    """A connection to the service with its hello done (`service_api.Connection`), starting the
    service when none answers and `start`. ServiceUnavailable when there is still none.
    `keepalive`: the service stays up while this connection is open."""
    from .wire import Method

    connection = _connect(timeout, should_start)
    try:
        if hasattr(connection, "hello_parameters"):  # the drop folder's: each request carries its own hello
            connection.hello_parameters = _build_hello(is_keepalive)
            answer = connection.call(Method.HELLO)
        else:
            answer = connection.call(Method.HELLO, _build_hello(is_keepalive))
        _note_answered(getattr(connection, "root", None), answer)
    except BaseException:
        connection.close()
        raise
    return connection


def request(method: str, parameters: dict, *, timeout: float = REQUEST_TIMEOUT_S, fds=(), should_start: bool = True):
    """Send one request (with `fds`, open files the service reads) and return its result. ServiceUnavailable,
    `service_api.ServiceError` for an error answer (the hello's too), OSError when the connection breaks. Its hello goes
    in the same write. Open files cross over SCM_RIGHTS: the request names how many (`wire.FDS_FIELD`), the service
    answers `fds.ready` when it can take them, then they follow. Through the drop folder (`is_through_drop`, N1-3) none
    cross: `transports.FdsUnsupportedError`."""
    from . import paths
    from .service_api import ServiceError

    if method in FENCED_SDK_METHODS:
        check_own_service_first()
    for attempt in (0, 1):
        failed = None
        asked_root = str(paths.root_dir())
        with _connect(timeout, should_start) as connection:
            try:
                result = call_on(connection, method, parameters, fds=fds, should_hello=True)
            except ServiceError as exc:
                failed, result = exc, None
            hello = getattr(connection, "hello_answer", None) or {}
        # An older machine service (C1): an SDK process (M-2) whose call failed there or needs what
        # it lacks moves to a delivery service of its own, and the call goes there. A held stream is
        # always an SDK process's (only the SDK's relay sends one), and needs the stream cap too.
        is_stream = parameters.get("stream") is True
        needs = STREAM_CAPS if is_stream else SDK_CAPS
        if (attempt == 0 and (_is_start_asked or is_stream) and is_older(hello, needs)
                and (failed or method in NEEDS_SDK_CAPS) and use_own_service()):
            if is_stream:
                _log.warning("probe: the Probe service on this machine is older than this SDK and cannot carry "
                             "live streams; this process uses a Probe service of its own")
            should_start = True
            continue
        # The backstop (T1): a fence the first check cannot see (another network namespace). Once.
        # Another thread may have switched meanwhile: then this one retries there too.
        if attempt == 0 and method in FENCED_SDK_METHODS and _is_sandboxed_refusal(failed) and (
                use_own_service("the Probe service on this machine refused this process as sandboxed")
                or str(paths.root_dir()) != asked_root):
            should_start = True
            continue
        if failed is not None:
            raise failed
        return result
    raise ServiceUnavailable("older")


def _is_sandboxed_refusal(failed) -> bool:
    from .vocabularies import RefusedReason
    from .wire import ErrorCode

    data = getattr(failed, "data", None)
    return (getattr(failed, "code", None) == ErrorCode.REFUSED and isinstance(data, dict)
            and data.get("reason") == RefusedReason.SANDBOXED)


def call_on(connection, method: str, parameters: dict, *, fds=(), should_hello: bool = False) -> object:
    """`request` on an open connection; `hello`: this connection's hello goes first, pipelined. A drop
    folder channel's request always carries its hello (`_call_on_drop`)."""
    from .service_api import ServiceError
    from .transports import DeadlinePassed, DropChannel, read_message_by_deadline
    from .wire import FDS_FIELD, FDS_READY_TOPIC, JSONRPC, Method, encode
    from .wire import request as make_request

    if isinstance(connection, DropChannel):
        return _call_on_drop(connection, method, parameters, fds)
    fds = list(fds)
    if fds:
        parameters = {**parameters, FDS_FIELD: len(fds)}
    lines = b""
    hello_id = None
    if should_hello:
        connection._next_id += 1
        hello_id = connection._next_id
        lines += encode(make_request(hello_id, Method.HELLO, _build_hello()))
    connection._next_id += 1
    id_ = connection._next_id
    connection.sock.sendall(lines + encode(make_request(id_, method, parameters)))
    pending = bool(fds)
    wait = connection.sock.gettimeout()
    sent_at, starting_until = time.monotonic(), None
    if hello_id is not None:
        connection.sock.settimeout(HELLO_WAIT_S if wait is None else min(wait, HELLO_WAIT_S))
    while True:
        try:
            message = read_message_by_deadline(connection)  # progress events never hold it past the caller's deadline
        except TimeoutError as exc:
            if hello_id is None or isinstance(exc, DeadlinePassed):
                raise
            if starting_until is None:  # D13 b: a service still starting is waited for, once, inside its start
                from . import start_budget

                # Read for the root this process uses now: one it has left since (D13 c) is never waited on.
                root = getattr(connection, "root", None)
                is_left = root is not None and root != _get_root()
                starting_until = (None if is_left else start_budget.get_start_end(is_accepted=True)) or 0.0
            left = min(starting_until, sent_at + wait if wait is not None else starting_until) - time.monotonic()
            if left > 0:
                connection.sock.settimeout(left)
                continue
            if starting_until:
                raise ServiceUnavailable("starting", "it was still starting and did not answer in time",
                                         is_sent=True) from None
            _mark_silent(getattr(connection, "root", None))
            raise ServiceUnavailable("silent", f"no answer to its hello in {HELLO_WAIT_S:g}s", is_sent=True) from None
        if message.get("method") == "event" and "id" not in message:
            event = message.get("params") or {}
            if pending and event.get("topic") == FDS_READY_TOPIC and event.get("id") == id_:
                socket.send_fds(connection.sock, [b"\0"], fds)
                pending = False
            continue
        if message.get("jsonrpc") != JSONRPC or message.get("id") not in (id_, hello_id):
            continue
        if "error" in message:
            error_body = message["error"] or {}
            raise ServiceError(int(error_body.get("code", 0)), str(error_body.get("message", "")), error_body.get("data"))
        if message.get("id") == hello_id:
            connection.hello_answer = message.get("result")
            _note_answered(getattr(connection, "root", None), connection.hello_answer)
            hello_id = None
            connection.sock.settimeout(wait)
            continue
        return message.get("result")


def _mark_silent(root: str | None = None) -> None:
    """Back off from the root this process uses now; a late timeout from a `root` it has left marks nothing (D13 c, H5)."""
    global _silent_until
    with _lock:
        if root is None or root == _get_root():
            _silent_until = time.monotonic() + SILENT_BACKOFF_S


def _get_root() -> str:
    from . import paths

    return str(paths.root_dir())


def _note_answered(root: str | None, answer: object) -> None:
    """A hello answered on `root`: its answer is this process's service's and its silence ends, unless the process
    has left that root since (a late answer from the machine service never lifts its own root's back-off, D13 c).
    Under `_lock`, as the move and `_mark_silent` are: no move slips between the check and the update."""
    global _silent_until
    with _lock:
        if root is not None and root != _get_root():
            return
        _hello.clear()
        _hello.update(answer if isinstance(answer, dict) else {})
        _silent_until = 0.0


def hello_answer() -> dict:
    """The last `service.hello` answer this process had (empty before its first request)."""
    with _lock:
        return dict(_hello)


def is_fate_shared() -> bool:
    """The service this process last spoke to goes when this job goes (H2), on real evidence only (M-4): this process
    runs in a job that ends all its processes (a container, a pod, a Slurm job), and the service is its own (a delivery
    service this SDK started inside it) or shares its cgroup (or, in a container, its pid namespace). A desktop
    terminal's processes share a cgroup too: no evidence there. Linux reads /proc. Never raises."""
    from probe.foundation.identity import get_environment

    try:
        environment = get_environment()
        if not environment.is_in_job:
            return False
        hello = hello_answer()
        if hello.get("role") == "delivery":
            return True
        pid = hello.get("pid")
        if not isinstance(pid, int) or not os.path.isdir(f"/proc/{pid}"):
            return False
        with open("/proc/self/cgroup", encoding="utf-8") as mine, open(f"/proc/{pid}/cgroup", encoding="utf-8") as its:
            if mine.read() == its.read():
                return True
        return environment.is_container and os.stat("/proc/self/ns/pid").st_ino == os.stat(f"/proc/{pid}/ns/pid").st_ino
    except (OSError, ValueError):
        return False


def get_start_id() -> str | None:
    """Which start of the service the last hello came from (`pid` and `started_at`): a key it
    held in memory is gone once this changes (M5)."""
    hello = hello_answer()
    if not hello.get("pid"):
        return None
    return f"{hello.get('pid')}@{hello.get('started_at')}"


# -- holding the service open ----------------------------------------------------------


def hold_open() -> None:
    """Keep the service up while this process lives (a keep-alive connection, plan D9): a delivery
    service idles out 5 s after its last client, and the next request would pay its start again.
    Idempotent; a thread of its own, which connects again when the service restarts (the next
    request starts one that stopped) and lets go when the service's folder changes or on `release`."""
    global _holder, _held_folder
    from . import paths

    if _is_drop_picked():
        return  # no connection to hold through the drop folder: the OS starts the service for each request
    with _lock:
        if _holder is not None and _holder.is_alive() and _held_folder == str(paths.service_dir()):
            return
        _held_folder = str(paths.service_dir())
        _release.clear()
        _holder = threading.Thread(target=_hold, args=(_held_folder,), name="probe-service-hold", daemon=True)
        try:
            _holder.start()
        except RuntimeError:  # interpreter shutting down: nothing to hold
            _holder = None


def release() -> None:
    """Let the held service go (tests; a process that is done with Probe)."""
    _release.set()
    _drop_held()


def _drop_held() -> None:
    """Close the keep-alive connection; its thread, blocked reading it, wakes (a `shutdown`: a bare
    `close` from another thread does not wake a `recv`) and lets go when the folder changed."""
    with _lock:
        connection = _held_connection.pop("connection", None)
    if connection is not None:
        with contextlib.suppress(OSError):
            connection.sock.shutdown(socket.SHUT_RDWR)
        connection.close()


_release = SignalSafeEvent()
_held_folder = ""
_held_connection: dict = {}


def _hold(folder: str) -> None:
    from . import paths, service_api

    while not _release.is_set() and str(paths.service_dir()) == folder and not _is_drop_picked():
        try:
            with open_connection(timeout=START_WAIT_S, should_start=False, is_keepalive=True) as connection:
                if not hasattr(connection, "sock"):  # this very open found the socket refused: no drop folder hold
                    return
                with _lock:
                    _held_connection["connection"] = connection
                connection.sock.settimeout(None)
                while not _release.is_set() and connection.sock.recv(65536):
                    pass  # events: none subscribed; EOF when the service stops
        except (OSError, ValueError, service_api.ServiceError):
            pass
        finally:
            with _lock:
                _held_connection.pop("connection", None)
        _release.wait(HOLD_RETRY_S)


# -- telemetry -----------------------------------------------------------------------


def stamp(entries: list) -> list:
    """Give each telemetry entry a `uuid` of its own (kept if present): PostHog collapses events
    sharing one, so a batch resent after a lost answer counts once."""
    for entry in entries:
        if isinstance(entry, dict):
            entry.setdefault("uuid", str(uuid.uuid4()))
    return entries


def telemetry(entries: list, *, should_confirm: bool = False) -> bool:
    """Hand one batch of telemetry entries this process built to the service (`telemetry.send`, plan D10: the only way a
    client sends it). True when it took them; False drops the batch. `should_confirm`: True only once the service POSTed
    it and PostHog answered 2xx (a record cleared or claimed once sent, C4); a service from before `confirm` answers as
    it took it. One resend under the same id when the first answer was lost. Only a process whose SDK started the
    service (`start_soon`) starts it for telemetry; the CLI's never does (M6). Never raises."""
    try:
        from probe.foundation.service_api.env import MAX_TELEMETRY_ENTRIES
        from probe.foundation.service_api.wire import Method

        if not entries or len(entries) > MAX_TELEMETRY_ENTRIES:
            return False
        parameters = {"entries": stamp(entries), "id": uuid.uuid4().hex}
        if should_confirm:
            parameters["confirm"] = True
        timeout = TELEMETRY_CONFIRM_TIMEOUT_S if should_confirm else TELEMETRY_TIMEOUT_S
        for attempt in range(2):
            try:
                answer = request(Method.TELEMETRY_SEND, parameters, timeout=timeout, should_start=_is_start_asked)
                if not isinstance(answer, dict) or answer.get("accepted") is not True:
                    return False
                return answer.get("sent", True) is True if should_confirm else True
            except ServiceUnavailable:
                return False
            except OSError:
                if attempt:
                    return False
        return False
    except Exception:  # noqa: BLE001 -- observability must never become observable
        return False


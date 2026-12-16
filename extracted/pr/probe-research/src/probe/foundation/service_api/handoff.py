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
#: The state root under the outbox root, on a home nobody can write (`prepare_state_root`).
FALLBACK_ROOT_NAME = ".probe-service"
#: An SDK's own state root beside an older machine service (C1, the D13 pattern): under the
#: state dir, else (a read-only home) under the outbox root, never the read-only fallback's name.
OWN_ROOT_NAME = "sdk-service"
OWN_FALLBACK_ROOT_NAME = ".probe-sdk-service"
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
SILENT_BACKOFF_S = 30.0


class ServiceUnavailable(ConnectionError):
    """No service answered, even after a start; `outcome` is `ensure`'s (`start.Ensured`)."""

    def __init__(self, outcome: str, detail: str = "") -> None:
        super().__init__(f"the Probe service is not running here ({outcome}){': ' + detail if detail else ''}")
        self.outcome = outcome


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


_lock = threading.Lock()
#: The last `service.hello` answer: its `caps` and `outbox_journals`.
_hello: dict = {}
#: The keep-alive thread (`hold_open`), and whether it should run.
_holder: threading.Thread | None = None


def _reset_after_fork() -> None:
    # A lock held at a fork (a DataLoader worker) stays held in the child; the holder thread is the
    # parent's and is not running here (nor is its connection this process's to close).
    global _lock, _check_lock, _holder, _drain_hello_lock
    _lock = threading.Lock()
    _check_lock = threading.Lock()
    _drain_hello_lock = threading.Lock()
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
    from probe.foundation.service_api.env import MAX_HOOK_ENV, MAX_HOOK_ENV_VALUE, runtime_env_name

    env = {}
    for name, value in os.environ.items():
        if not runtime_env_name(name) or (name == "PROBE_BASE_URL" and not value):
            continue
        if len(value) <= MAX_HOOK_ENV_VALUE and "\0" not in value:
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
    """Where no client can write the service's default folder (a read-only home in a container),
    the state root moves under the outbox root, which the SDK writes anyway (plan D9 task 21):
    this process's root (`paths.set_root`, never `os.environ` from a thread), which the service it
    starts gets as PROBE_SERVICE_ROOT."""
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
    paths.set_root(os.path.join(str(outbox_root), FALLBACK_ROOT_NAME))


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
    """The machine service cannot serve this SDK process (C1: it is older; T1: it would refuse it as
    sandboxed): this process uses a delivery service of its own under its own state root
    (`paths.set_root`, the D13 pattern; PROBE_SERVICE_ROOT for the service it starts), which its next
    request starts. One stderr line names `reason` and the folder. True when it switched now; False
    when it already uses one."""
    from probe.foundation.outbox_root import set_job_outbox_root

    from . import paths

    with _lock:
        if _own_root:
            return False
        root = get_own_root()
        _own_root.append(str(root))
        paths.set_root(str(root))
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


#: `<service dir>/outbox-roots/`: one file per outbox root a process on this machine queued in off the home (D12),
#: so the machine's service finds one in a temp dir only that process named (a job's own `$TMPDIR`).
RECORDED_ROOTS_DIRNAME = "outbox-roots"
_recorded: set = set()


def record_outbox_root(root) -> None:
    """Note ``root`` for this machine's service (`get_recorded_outbox_roots`), once per process. Never raises."""
    import hashlib

    from probe.foundation.durable.durable import write_text_atomic

    from . import paths

    key = str(root)
    if key in _recorded:
        return
    _recorded.add(key)
    try:
        folder = paths.service_dir() / RECORDED_ROOTS_DIRNAME
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        write_text_atomic(folder / hashlib.sha256(key.encode()).hexdigest()[:16], key + "\n", mode=0o600)
    except Exception:  # noqa: BLE001 -- a note for the service's sweep, never a failed write
        pass


def get_recorded_outbox_roots() -> list:
    """The outbox roots processes on this machine noted (`record_outbox_root`) that are still there; the note of
    one gone (a job's temp dir, removed with the job) is dropped."""
    from pathlib import Path

    from . import paths

    found = []
    try:
        notes = sorted((paths.service_dir() / RECORDED_ROOTS_DIRNAME).iterdir())
    except OSError:
        return found
    for note in notes:
        try:
            root = Path(note.read_text(errors="replace").strip())
            if not root.is_absolute():
                continue
            if os.path.lexists(root):
                found.append(root)
            else:
                note.unlink()
        except OSError:
            continue
    return found


def get_job_outbox_roots(fallback_roots) -> list:
    """Every outbox of a service of a process's own here (Q1, `set_job_outbox_root`): in each own root under
    the state dir and under each of ``fallback_roots`` (`get_own_root`), so the machine's service drains a job's
    queue once that job and its service are gone (D12)."""
    from pathlib import Path

    from probe.foundation.outbox_root import JOB_OUTBOX_NAME

    from . import paths

    found = []
    for parent in (paths.state_dir() / OWN_ROOT_NAME, *(Path(root) / OWN_FALLBACK_ROOT_NAME for root in fallback_roots)):
        try:
            jobs = sorted(child for child in parent.iterdir() if child.name != JOB_OUTBOX_NAME and child.is_dir()
                          and not child.is_symlink())
        except OSError:
            continue
        found += [own / JOB_OUTBOX_NAME for own in (parent, *jobs) if (own / JOB_OUTBOX_NAME).is_dir()]
    return found


def _get_job_name() -> str:
    """This job's folder name: `slurm-<job id>-<node>`, or `pod-<pod name>`; "" outside a job."""
    from probe.foundation.identity import get_environment

    return get_environment().job_name


_is_first_checked = False
#: Held for the whole check: a request racing `start_soon`'s thread waits for its answer.
_check_lock = threading.Lock()


def check_own_service_first() -> None:
    """OV1: before its first SDK request, an SDK process the machine service would refuse moves to a
    service of its own (`use_own_service`): one with no_new_privs (the Landlock doubt,
    `callers.is_landlock_possible`) unless the machine service counts it unfenced or serves it fenced
    (`SDK_FENCED_CAP`, D31, N1), and one holding its own PROBE_TOKEN where the machine's login is retired
    (`start.is_retired`: the mark is in the shared root, so on an NFS home one machine's revoke stops
    every node). Not under a PROBE_SERVICE_ROOT someone named. Once per process; never raises."""
    global _is_first_checked
    from . import paths, start

    with _check_lock:
        if _is_first_checked or _own_root:
            return
        _is_first_checked = True
        if is_under_service() or os.environ.get(paths.SERVICE_ROOT_ENV):
            return
        try:
            if os.environ.get("PROBE_TOKEN") and start.is_retired():
                use_own_service("Probe refused this machine's login for good, and this job has its own PROBE_TOKEN")
            elif start._has_no_new_privs() and not _is_served_here():  # noqa: SLF001
                use_own_service("this process runs with no_new_privs, so the Probe service on this machine "
                                "would refuse it as sandboxed")
        except Exception:  # noqa: BLE001 -- the request goes on as it would have; its refusal is the backstop
            pass


#: The machine service's answer to this process's hello saying `drains_itself` (N1): asked once, then kept.
_drain_hello: list = []
_drain_hello_lock = threading.Lock()


def is_fenced_sdk_served(api_url: str | None = None, *, should_keep_miss: bool = False) -> bool:
    """Is this process a sandboxed job the machine service serves (N1): its hello answer says `fenced` and
    `sdk_fenced`? Then this process sends its own queue (`pick_drainer`'s thread) and its every hello says
    `drains_itself` (D-N1-4). An answer is kept for the process, as its drainer is picked once (D1); a miss
    is asked again unless a client picked its drainer on it. No machine service, an older one, or a process
    under a service: False."""
    return _is_served_fenced(_get_drain_hello(api_url, should_keep_miss=should_keep_miss))


def _is_served_here() -> bool:
    """Does the machine service serve this process's SDK methods: it is not fenced there, or it is and served."""
    from .wire import HELLO_FENCED

    answer = _get_drain_hello()  # one ask: a miss is not kept, so a second call would ask again
    return answer.get(HELLO_FENCED) is False or _is_served_fenced(answer)


def _is_served_fenced(answer: dict) -> bool:
    """A hello answer that serves this process fenced: `fenced` and `sdk_fenced`, and through the drop folder
    `Cap.DROP_BODIES` too (N1-3: an older drop door would send a big body empty)."""
    from .vocabularies import Cap
    from .wire import HELLO_FENCED

    caps = answer.get("caps") or []
    return (answer.get(HELLO_FENCED) is True and SDK_FENCED_CAP in caps
            and (Cap.DROP_BODIES in caps or not _is_drop_picked()))


def _get_drain_hello(api_url: str | None = None, *, should_keep_miss: bool = False) -> dict:
    """The machine service's answer, kept once one answered; none (no service yet, a timeout) is asked again,
    unless `should_keep_miss`: a client picked its drainer on it, and a later answer must not make this
    process's hellos say `drains_itself` under that client's service drain. `api_url`: the API the first
    client sends to (its `base_url`, which may be no env's)."""
    with _drain_hello_lock:
        if not _drain_hello:
            if is_under_service():
                _drain_hello.append({})
            else:
                try:
                    answer = _ask_hello_draining_itself(api_url)
                except Exception:  # noqa: BLE001 -- unknown now: served as before N1, asked again later
                    answer = None
                if answer is not None or should_keep_miss:
                    _drain_hello.append(answer or {})
        return _drain_hello[0] if _drain_hello else {}


def _ask_hello_draining_itself(api_url: str | None = None) -> dict | None:
    """The machine service's answer to a hello saying `drains_itself`: on its socket, else (a sandbox refused
    it) through the drop folder (N1-3). None when no service answers."""
    from .vocabularies import Client
    from .wire import Method, build_hello

    hello = build_hello(Client.SDK, version(), does_drain_itself=True, sends_to=api_url)
    connection = _open_socket(0.5)
    if connection is None:
        if not _is_drop_picked() or time.monotonic() < _silent_until:
            return None
        from .transports import DROP_TIMEOUT_S, DropTransport
        from .transports.drop import TAKE_TIMEOUT_S

        try:  # a service the OS starts for it may take over 10 s: the drop folder's take window, as any request's
            answer = DropTransport().connect(TAKE_TIMEOUT_S + DROP_TIMEOUT_S, client=Client.SDK,
                                             client_version=version(), hello=hello).call(Method.HELLO)
        except ConnectionRefusedError:  # nothing took it: none is asked for a while
            _mark_silent()
            return None
        return answer if isinstance(answer, dict) else None
    with connection:
        connection.sock.settimeout(HELLO_WAIT_S)
        answer = connection.call(Method.HELLO, hello)
    return answer if isinstance(answer, dict) else None


# -- the drop folder (N1-3) --------------------------------------------------------------


def is_through_drop() -> bool:
    """Does this process reach the machine service through the drop folder: a sandbox refused it the socket at a
    connect (`transports`, picked once a process; an SDK client's first, `pick_drainer`'s hello)? Never for a
    service of this process's own (`_own_root`): the drop folder is the machine service's. Asks nothing."""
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
    sandbox refused it (EPERM/EACCES). A service of this process's own is never picked for."""
    from .service_api import Connection
    from .transports import FENCED_ERRNOS, DropTransport, SocketTransport, set_transport

    try:
        connection = Connection.open(timeout)
    except PermissionError as exc:
        # A private-folder check raises PermissionError too, with no errno: never read as fenced.
        if exc.errno in FENCED_ERRNOS and not _own_root:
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
    """`call_on` through the drop folder: its hello and the request in one request file, no fds. A request no
    service took is a service not running (`ServiceUnavailable`); with time to start one (DROP_TIMEOUT_S) this
    process then asks none for SILENT_BACKOFF_S, as for a silent socket."""
    from . import paths
    from .transports import DROP_TIMEOUT_S
    from .transports.drop import DROP_BODIES_DIRNAME
    from .wire import Method

    channel.hello_parameters = _build_hello()
    channel.hello = {}  # this request's own answer only: a stale one never lifts a silence it found
    sink = parameters.get("body_sink_file") if method == Method.API_CALL else None
    channel.progress_path = (os.path.join(paths.get_drop_dir(), DROP_BODIES_DIRNAME, sink)
                             if isinstance(sink, str) else None)
    try:
        return channel.call(method, parameters, fds)
    except ConnectionRefusedError:
        if channel.timeout >= DROP_TIMEOUT_S:
            _mark_silent()
        raise ServiceUnavailable("silent", "no Probe service took its request in the drop folder") from None
    finally:
        if channel.hello:
            channel.hello_answer = channel.hello
            _remember_hello(channel.hello)
            _lift_silence()


def _does_drain_itself() -> bool:
    """This process's hellos say `drains_itself`: only once it was asked and is served so (never asks here)."""
    with _drain_hello_lock:
        is_asked = bool(_drain_hello)
    return is_asked and is_fenced_sdk_served()


def find_sdk_python() -> str:
    """The interpreter a delivery service runs on: this process's when it is a Python, else (an
    embedded one: Blender, Isaac Sim's kit, uWSGI; a relative `sys.executable`) the base
    interpreter, `<sys.prefix>/bin/python3`, then `/proc/self/exe`'s; none named like a Python: an
    absolute `sys.executable` as before (a renamed one); else ""."""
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
    from ..durable import removal
    from . import start

    watched = removal.get_watched_folder()
    if removal.was_removed() or (watched is not None and removal.is_removed(watched)):
        # Probe was uninstalled under this process (a run that kept training): never a service again.
        return start.Ensured.UNINSTALLING
    try:
        prepare_state_root(outbox_root)
        python = find_sdk_python()
        # Its `probe` may sit where `-I` cannot see it (`pip install --user`, PYTHONPATH), so its
        # folder goes along (H1); the API this SDK writes to is the delivery service's own (M-5).
        # Its proxies, CA files and config path too (H-2): a container behind an egress proxy, or with a
        # company CA, reaches the API through them; a fenced caller's calls use these, never its own.
        from .env import is_fence_endpoint_name

        starter = {name: value for name, value in os.environ.items() if is_fence_endpoint_name(name)}
        # An own service writes where this job's SDK does, even one no client started (T1).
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
    from . import paths, service_api, start

    if time.monotonic() < _silent_until and not _closing_count[0]:
        raise ServiceUnavailable("silent", "it did not answer lately")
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
            raise ServiceUnavailable(outcome)
    if connection is None:
        raise ServiceUnavailable("not_started")
    connection.sock.settimeout(timeout)
    return connection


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
            _remember_hello(connection.call(Method.HELLO))
        else:
            _remember_hello(connection.call(Method.HELLO, _build_hello(is_keepalive)))
        _lift_silence()
    except BaseException:
        connection.close()
        raise
    return connection


def request(method: str, parameters: dict, *, timeout: float = REQUEST_TIMEOUT_S, fds=(), should_start: bool = True):
    """Send one request (with `fds`, open files the service reads) and return its result.
    ServiceUnavailable, `service_api.ServiceError` for an error answer (the hello's too), OSError
    when the connection breaks. Its hello goes in the same write. Open files cross over
    SCM_RIGHTS: the request names how many (`wire.FDS_FIELD`), the service answers `fds.ready`
    when it can take them, then they follow. Through the drop folder (`is_through_drop`, N1-3) none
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
    from .transports import DropChannel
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
    if hello_id is not None:
        connection.sock.settimeout(HELLO_WAIT_S if wait is None else min(wait, HELLO_WAIT_S))
    while True:
        try:
            message = connection._read_message()
        except TimeoutError:
            if hello_id is not None:
                _mark_silent()
                raise ServiceUnavailable("silent", f"no answer to its hello in {HELLO_WAIT_S:g}s") from None
            raise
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
            _remember_hello(connection.hello_answer)
            _lift_silence()
            hello_id = None
            connection.sock.settimeout(wait)
            continue
        return message.get("result")


def _mark_silent() -> None:
    global _silent_until
    _silent_until = time.monotonic() + SILENT_BACKOFF_S


def _lift_silence() -> None:
    """A hello was answered: the back-off ends at once (M-1)."""
    global _silent_until
    _silent_until = 0.0


def _remember_hello(answer: object) -> None:
    with _lock:
        _hello.clear()
        if isinstance(answer, dict):
            _hello.update(answer)


def hello_answer() -> dict:
    """The last `service.hello` answer this process had (empty before its first request)."""
    with _lock:
        return dict(_hello)


def is_fate_shared() -> bool:
    """The service this process last spoke to goes when this job goes (H2), on real evidence only
    (M-4): this process runs in a job that ends all its processes (a container, a pod, a Slurm job),
    and the service is its own (a delivery service this SDK started inside it) or shares its cgroup
    (or, in a container, its pid namespace). A desktop terminal's processes share a cgroup too: no
    evidence there. Linux reads /proc. Never raises."""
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


_release = threading.Event()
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
    """Hand one batch of telemetry entries this process built to the service (`telemetry.send`, plan
    D10: the only way a client sends it). True when it took them; False drops the batch. `should_confirm`:
    True only once the service POSTed it and PostHog answered 2xx (a record cleared or claimed once
    sent, C4); a service from before `confirm` answers as it took it. One resend under the same id
    when the first answer was lost. Only a process whose SDK started the service (`start_soon`)
    starts it for telemetry; the CLI's never does (M6). Never raises."""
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


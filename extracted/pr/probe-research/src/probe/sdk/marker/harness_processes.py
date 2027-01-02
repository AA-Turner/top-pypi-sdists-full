# ---------------------------------------------------------------------------
# WHICH SESSION RUNS THIS PROCESS, for a harness that does not say.
#
#   <state_dir>/harness-processes/<pid>-<start>.json
#       {"harness": "<registry id>", "session_id": "<uuid>", "updated_at": 1790000000.0}
#
# Claude Code, Codex and pi put the session id in every shell they start; Kimi
# Code puts none there. Its hooks (children of the harness process) write this
# record for the harness process itself, found by the title the harness gives
# its own process (the registry's `process_title`). A `probe` command or a
# training script the harness starts walks up its parents to the same process
# and reads the record. `<start>` is the process's start time, so a recycled pid
# never reads a dead session's record. Linux reads /proc; macOS asks `ps` once.
#
# The same walk names the agent running a process when two agents' variables are
# set (a Codex started from a Claude Code shell inherits Claude Code's): the
# agents above it, nearest first (`find_agent_ancestors`,
# `agent_session.harness_process_env`).
# ---------------------------------------------------------------------------

HARNESS_PROCESSES_DIRNAME = "harness-processes"
#: How far up a lookup walks: harness -> shell -> (wrappers) -> probe.
_ANCESTOR_LIMIT = 16


def harness_processes_dir() -> Path:
    return state_dir() / HARNESS_PROCESSES_DIRNAME


#: Script runtimes: a process started as `node /usr/local/bin/pi` is pi. Where
#: the script never retitles itself, or the platform does not show the new
#: title (macOS `ps`), the runtime is all the first word says.
_SCRIPT_RUNTIMES = ("node", "nodejs", "bun")


def _title_of(argv: "list[str]") -> str:
    """A process's title from its argv: the script a runtime runs, else argv[0]."""
    if not argv:
        return ""
    if os.path.basename(argv[0]) in _SCRIPT_RUNTIMES and len(argv) > 1 and not argv[1].startswith("-"):
        return argv[1]
    return argv[0]


def _proc_linux(pid: int) -> "tuple[int, str, str] | None":
    """(parent pid, start time, title) from /proc, or None."""
    try:
        with open(f"/proc/{pid}/stat", "rb") as fh:
            stat_line = fh.read().decode("utf-8", "replace")
        with open(f"/proc/{pid}/cmdline", "rb") as fh:
            argv = [part.decode("utf-8", "replace") for part in fh.read().split(b"\0") if part]
    except OSError:
        return None
    argv0 = _title_of(argv)
    # comm may hold spaces and parentheses: the fields start after the LAST ')'.
    fields = stat_line.rsplit(")", 1)[-1].split()
    try:
        return int(fields[1]), fields[19], argv0
    except (IndexError, ValueError):
        return None


def _ps_table() -> "dict[int, tuple[int, str, str]]":
    """Every process as {pid: (parent pid, start time, title)}, from one `ps`."""
    import subprocess  # noqa: PLC0415 -- only off Linux

    try:
        # LC_ALL=C and TZ=UTC: `lstart` is the record key, so it must read the
        # same in the hook and in the command, whatever their locale or zone.
        out = subprocess.run(
            ["ps", "-A", "-ww", "-o", "pid=,ppid=,lstart=,command="],
            capture_output=True, text=True, timeout=3, check=False,
            env={**os.environ, "LC_ALL": "C", "TZ": "UTC"},
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    table = {}
    for line in out.splitlines():
        parts = line.split(None, 7)  # pid, ppid, 5 words of lstart, command
        if len(parts) < 8:
            continue
        try:
            table[int(parts[0])] = (int(parts[1]), "-".join(parts[2:7]), _title_of(parts[7].split()))
        except ValueError:
            continue
    return table


_PIDPATH: list = []  # macOS `proc_pidpath`, loaded once (`_get_executable_path`)


def _get_executable_path(pid: int) -> "str | None":
    """The file a process runs, from the macOS kernel (`proc_pidpath`); None
    elsewhere. The hooks' copy of this module cannot import
    `probe.foundation.service_api.procid.get_executable_path`, its twin."""
    import sys  # noqa: PLC0415

    if sys.platform != "darwin":
        return None
    try:
        import ctypes  # noqa: PLC0415

        if not _PIDPATH:
            for library in ("/usr/lib/libproc.dylib", "/usr/lib/libSystem.B.dylib"):
                try:
                    pidpath = ctypes.CDLL(library).proc_pidpath
                except (OSError, AttributeError):
                    continue
                pidpath.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
                pidpath.restype = ctypes.c_int
                _PIDPATH.append(pidpath)
                break
            else:
                _PIDPATH.append(None)
        if _PIDPATH[0] is None:
            return None
        buffer = ctypes.create_string_buffer(4096)  # PROC_PIDPATHINFO_MAXSIZE
        if _PIDPATH[0](pid, buffer, 4096) <= 0:
            return None
        return buffer.value.decode("utf-8", "replace") or None
    except Exception:  # noqa: BLE001 -- a Python without ctypes: the `ps` title stands
        return None


def _get_walk_start(pid: "int | None") -> "tuple[int | None, bool]":
    """(the process a walk from `pid` starts at, whether it is the caller a Probe
    service child serves): `pid`, else PROBE_CALLER_PID, else the hook host's
    PROBE_HOOK_PARENT_PID, else (None, False): the caller's own default (`_ancestors`:
    this process's parent; the namespace check: this process)."""
    if pid is not None:
        return pid, False
    caller = os.environ.get("PROBE_CALLER_PID", "")
    if caller.isascii() and caller.isdigit() and int(caller) > 1:
        return int(caller), True
    hosted = os.environ.get("PROBE_HOOK_PARENT_PID", "")
    if hosted.isascii() and hosted.isdigit() and int(hosted) > 1:
        return int(hosted), False
    return None, False


def _ancestors(pid: "int | None" = None) -> "list[tuple[int, str, str]]":
    """(pid, start time, title) for `pid` (default: this process's parent) and
    each process above it, nearest first. Empty where processes can't be read.

    A hook event run by the warm hook host (`hooks/zygote.py`, plan A0) has the
    host for a parent, not the harness: the host names the harness's process
    in PROBE_HOOK_PARENT_PID, and the walk starts there. A `probe` command the
    Probe service runs (`cli.run`) has the service's CLI host for a parent: the
    service names the shim it serves in PROBE_CALLER_PID (`probe.foundation.caller`),
    and the walk is that shim's parents. It ends with pid 1 of this process
    namespace: a sandboxed Codex shell's whole view is itself and pid 1,
    `codex-linux-sandbox`."""
    if pid is None:
        start, is_caller = _get_walk_start(None)
        if is_caller:
            return _ancestors(start)[1:]
        pid = start if start is not None else os.getppid()
    current = pid
    table = None if os.path.isdir("/proc/self") else _ps_table()
    chain = []
    for _ in range(_ANCESTOR_LIMIT):
        if current < 1:
            break
        info = _proc_linux(current) if table is None else table.get(current)
        if info is None:
            break
        parent, start, title = info
        if table is not None:
            # `ps` cannot say where a path with a space ends: the Claude app keeps
            # Claude Code under `~/Library/Application Support/`, read as
            # `Application`. The kernel's path, when it starts with that word.
            path = _get_executable_path(current)
            if path and path.startswith(title + " "):
                title = path
        chain.append((current, start, title))
        current = parent
    return chain


#: A release asset named for its target (`codex-x86_64-unknown-linux-musl`) is that harness's binary too.
_TARGET_SUFFIX = ("-x86_64-", "-aarch64-", "-arm64-")


def _titled(title: str, wanted: str) -> bool:
    base = os.path.basename(title)
    return base == wanted or title == wanted or any(base.startswith(wanted + suffix) for suffix in _TARGET_SUFFIX)


#: The machine's own pid namespace: the kernel gives it this fixed inode (PROC_PID_INIT_INO).
_ROOT_PID_NAMESPACE = "pid:[4026531836]"


def _is_in_child_pid_namespace() -> bool:
    """Whether this process runs in a child pid namespace (a sandbox, a container):
    its pid 1 is not the machine's, and a pid another agent exported means nothing
    here. `NSpid` cannot say so where the sandbox mounted its own /proc; the
    namespace's identity can. Elsewhere (macOS: no /proc), False."""
    try:
        return os.readlink("/proc/self/ns/pid") != _ROOT_PID_NAMESPACE
    except OSError:
        return False


def _get_pid_namespace(pid: int) -> "str | None":
    """Another process's pid namespace (`pid:[<inode>]`), or None when unreadable."""
    try:
        return os.readlink(f"/proc/{pid}/ns/pid")
    except OSError:
        return None


def _is_walk_in_child_pid_namespace(pid: "int | None") -> bool:
    """Whether the walk from `pid` (default: this process, the caller a Probe service
    child serves (PROBE_CALLER_PID), or the hook host's harness pid
    (PROBE_HOOK_PARENT_PID): `_get_walk_start`) runs in a child pid namespace. The
    service child sits in the machine's namespace while its caller may be in a
    sandbox's, where an exported pid is numbered differently; an unreadable start
    process (another user's) counts as one, unproven."""
    if _is_in_child_pid_namespace():
        return True
    start, _is_caller = _get_walk_start(pid)
    if start is None or not os.path.isdir("/proc/self"):
        return False
    return _get_pid_namespace(start) != _ROOT_PID_NAMESPACE


def find_agent_ancestors(
    names: "dict[str, tuple[str, ...]]", pid: "int | None" = None, pids: "dict[int, str] | None" = None
) -> "tuple[list[tuple[str, int, bool]], bool]":
    """([(agent id, pid, sandbox)], complete): each ancestor titled one of `names`
    ({agent id: the names its process goes by}), else whose pid `pids` names
    ({pid: agent id}, the pid an agent exports: `CLAUDE_PID`), nearest first, and
    whether the walk read every process up to the machine's pid 1. `sandbox`: the
    namespace's pid 1 under a helper's name (`<name>-…`), as a sandboxed Codex
    shell sees only `codex-linux-sandbox` above it. In a child pid namespace (this
    process's or the walk's start process's, `_get_walk_start`) no pid is matched and
    the walk is never complete.
    ([], False) when unreadable. Never raises."""
    found = []
    try:
        nested = _is_walk_in_child_pid_namespace(pid)
        pids = {} if nested else (pids or {})
        chain = _ancestors(pid)
        for ancestor, _start, title in chain:
            helper = os.path.basename(title) if ancestor == 1 else ""
            named = next((agent for agent, wanted in names.items()
                          if any(_titled(title, name) for name in wanted)), None)
            if named is not None:
                found.append((named, ancestor, False))
            elif ancestor in pids:
                found.append((pids[ancestor], ancestor, False))
            else:
                helper_of = next((agent for agent, wanted in names.items()
                                  if any(helper.startswith(name + "-") for name in wanted)), None)
                if helper_of is not None:
                    found.append((helper_of, ancestor, True))
        return found, not nested and bool(chain) and chain[-1][0] == 1
    except Exception:  # noqa: BLE001 -- attribution must never break a command
        return [], False


def _process_record_path(pid: int, start: str) -> Path:
    return harness_processes_dir() / (f"{pid}-" + re.sub(r"[^A-Za-z0-9]", "", start) + ".json")


def record_harness_process(
    harness: str, session_id: str, process_title: "str | tuple[str, ...] | list[str]",
    loaded: "dict | None" = None,
) -> "Path | None":
    """From a hook: note that the nearest ancestor titled `process_title` (or any
    of several titles) runs `session_id` (replacing what it ran before: a TUI's
    /new and /resume). Also sweeps records of processes that are gone. None when
    no such ancestor exists or the record cannot be written. Never raises.

    Several titles because one harness process reads differently by platform:
    a harness that retitles itself shows the new title in Linux's /proc, while
    macOS's `ps` keeps the name it was started as (the registry's `binary`).

    `loaded`: what the process loaded (Kimi's plugin folders and manifests,
    `probe._shared.kimi_live.loaded_info`). Kimi reads its plugins once, at its
    start, and again only on `/reload`, which reopens the SAME session
    (SessionStart, source `resume`) from the folder it now loads: only that
    (the same session resumed from ANOTHER plugin folder while the one it ran
    from is still there), or a process's first record, writes it. A `/new`
    (source `startup`), a resume of another session, the same session closed
    and reopened (an editor's or server's `kimi acp`/`server`/`web`: no
    reload, the same folder) or any later event keeps it, and so does another
    folder whose old one is gone (the hook entry falls back to the newest one
    then). A first record proves nothing (`late`) when it comes
    LOADED_FIRST_SEEN_S or more after its process started (a `/new` in a
    process older than these hooks), or when anything Kimi read at its start
    (`loaded["read_at_start"]`: its plugin list and folders) changed after it."""
    titles = (process_title,) if isinstance(process_title, str) else tuple(t for t in process_title if t)
    if not (valid_session_id(session_id) and harness and titles):
        return None
    try:
        target = next(
            (
                (pid, start)
                for pid, start, title in _ancestors()
                if any(_titled(title, wanted) for wanted in titles)
            ),
            None,
        )
        if target is None:
            return None
        path = _process_record_path(*target)
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {"harness": harness, "session_id": session_id, "updated_at": time.time()}
        if loaded is not None:
            try:
                previous = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                previous = None
            previous = previous if isinstance(previous, dict) else {}
            before = previous.get("loaded")
            if isinstance(before, dict):
                old_root = before.get("plugin_root")
                reloaded = (loaded.get("source") == "resume" and not loaded.get("late")
                            and previous.get("session_id") == session_id
                            and isinstance(old_root, str) and old_root != loaded.get("plugin_root")
                            and os.path.isdir(old_root))
                if not reloaded:
                    loaded = before
            else:
                age = _process_age(target[1])
                if age is None or age >= LOADED_FIRST_SEEN_S or _changed_since(loaded, time.time() - age):
                    loaded = {**loaded, "late": True}
            record["loaded"] = loaded
        body = json.dumps(record)
        if not _publish_atomically(path, body):
            return None
        _sweep_process_records(keep=path)
        return path
    except Exception:  # noqa: BLE001 -- fail-soft: a hook must never break
        return None


#: A process's first `loaded` record proves what it loaded only this soon after
#: its start (Kimi runs SessionStart within seconds of starting).
LOADED_FIRST_SEEN_S = 120


def _changed_since(loaded: dict, started: float) -> bool:
    """Did anything the process read at its start (`read_at_start`) change
    after `started` (epoch seconds)? A path that cannot be read counts."""
    paths = loaded.get("read_at_start") or []
    for path in paths if isinstance(paths, list) else [paths]:
        try:
            if not isinstance(path, str) or os.stat(path).st_mtime >= started - 1:
                return True
        except OSError:
            return True
    return False


def _process_age(start: str) -> "float | None":
    """Seconds since a process started, from its `_ancestors` start time (Linux:
    clock ticks after boot; else `ps`'s UTC `lstart`), or None."""
    try:
        if start.isdigit():
            # The kernel's boot clock, not /proc/uptime: Sysbox and LXCFS show a container's own uptime there,
            # while /proc/<pid>/stat start times count from the host's boot (ages came out negative).
            return time.clock_gettime(time.CLOCK_BOOTTIME) - int(start) / os.sysconf("SC_CLK_TCK")
        import calendar  # noqa: PLC0415

        return time.time() - calendar.timegm(time.strptime(start, "%a-%b-%d-%H:%M:%S-%Y"))
    except (AttributeError, OSError, ValueError, IndexError, OverflowError):  # AttributeError: no CLOCK_BOOTTIME
        return None


#: Off Linux a record cannot be checked against its process: it is kept this long.
_RECORD_MAX_AGE_SECONDS = 14 * 86400


def _sweep_process_records(keep: Path) -> None:
    """Delete records whose process has exited (a pid gone, or reused by a
    process that started later). Off Linux, records older than
    `_RECORD_MAX_AGE_SECONDS` go instead."""
    if not os.path.isdir("/proc/self"):
        try:
            cutoff = time.time() - _RECORD_MAX_AGE_SECONDS
            for entry in harness_processes_dir().glob("*.json"):
                if entry != keep and entry.stat().st_mtime < cutoff:
                    entry.unlink()
        except OSError:
            pass
        return
    try:
        for entry in harness_processes_dir().glob("*.json"):
            if entry == keep:
                continue
            pid_text, _, start_text = entry.stem.partition("-")
            info = _proc_linux(int(pid_text)) if pid_text.isdigit() else None
            if info is None or re.sub(r"[^A-Za-z0-9]", "", info[1]) != start_text:
                entry.unlink()
    except (OSError, ValueError):
        return


def process_environ(pid: int) -> "dict[str, str] | None":
    """A process's own environment (Linux /proc only; None elsewhere or when
    unreadable): what it inherited, as opposed to what was set below it."""
    try:
        with open(f"/proc/{pid}/environ", "rb") as fh:
            raw = fh.read()
    except OSError:
        return None
    out = {}
    for item in raw.split(b"\0"):
        key, sep, value = item.partition(b"=")
        if sep:
            out[key.decode("utf-8", "replace")] = value.decode("utf-8", "replace")
    return out


def harness_launch_environ(
    title: str, pid: "int | None" = None, stop_titles: "tuple[str, ...] | list[str]" = ()
) -> "dict[str, str] | None":
    """The environment the nearest ancestor titled `title` (a harness's binary)
    was started with, or None. A harness may filter what its hooks inherit
    (Codex's `shell_environment_policy` drops `PROBE_SESSION_STATE`, issue
    3620); its own process still has what the researcher launched it with.
    The walk stops at an ancestor titled one of `stop_titles` (another coding
    agent, nearer than one titled `title`: whatever is above it launched that
    agent, not this session), and passes a match it cannot read (the wrapper
    above it was started with the same). Linux /proc only: elsewhere the walk
    would cost a `ps` and read nothing. Never raises."""
    if not title or not os.path.isdir("/proc/self"):
        return None
    try:
        for ancestor, _start, name in _ancestors(pid):
            if _titled(name, title):
                environ = process_environ(ancestor)
                if environ is not None:
                    return environ
            elif any(_titled(name, other) for other in stop_titles):
                return None
    except Exception:  # noqa: BLE001 -- a hook must never break
        return None
    return None


def harness_process(
    pid: "int | None" = None, stop_titles: "tuple[str, ...] | list[str]" = ()
) -> "tuple[str, str, int] | None":
    """(harness id, session id, harness pid) for the nearest recorded harness
    ancestor; see `harness_process_session`. Never raises. No record at all
    (no Kimi Code session on this machine) is None without walking the
    ancestors, which runs `ps` where there is no /proc: every `probe` command
    asks this (`agent_session.adopt_harness_process_session`)."""
    try:
        if not _any_harness_process_record():
            return None
        for ancestor, start, title in _ancestors(pid):
            if any(_titled(title, wanted) for wanted in stop_titles):
                return None
            path = _process_record_path(ancestor, start)
            if not path.is_file():
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            harness, session_id = data.get("harness"), data.get("session_id")
            if isinstance(harness, str) and harness and valid_session_id(session_id):
                return harness, session_id, ancestor
            return None
    except Exception:  # noqa: BLE001
        return None
    return None


def _read_process_record(pid: int, start: str, harness: str) -> "str | None":
    """The chat `harness`'s hook recorded for that exact process (`record_harness_process`), or None."""
    try:
        data = json.loads(_process_record_path(pid, start).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    session_id = data.get("session_id") if isinstance(data, dict) and data.get("harness") == harness else None
    return session_id if valid_session_id(session_id) else None


def _any_harness_process_record() -> bool:
    """Whether any harness process is recorded here (`record_harness_process`)."""
    try:
        with os.scandir(harness_processes_dir()) as entries:
            return any(entry.name.endswith(".json") for entry in entries)
    except OSError:
        return False


def harness_process_session(
    pid: "int | None" = None, stop_titles: "tuple[str, ...] | list[str]" = ()
) -> "tuple[str, str] | None":
    """(harness id, session id) a harness's hook recorded for the nearest
    ancestor of this process, or None. The walk stops at an ancestor titled one
    of `stop_titles` (another coding agent, nearer than any recorded one: a
    Claude Code started inside Kimi is Claude Code's). Never raises."""
    try:
        for ancestor, start, title in _ancestors(pid):
            if any(_titled(title, wanted) for wanted in stop_titles):
                return None
            path = _process_record_path(ancestor, start)
            if not path.is_file():
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            harness, session_id = data.get("harness"), data.get("session_id")
            if isinstance(harness, str) and harness and valid_session_id(session_id):
                return harness, session_id
            return None
    except Exception:  # noqa: BLE001
        return None
    return None




# ---------------------------------------------------------------------------
# A CHAT NO PERSON ATTENDS (Q3, audit 12-13), read once, at its start.
#
# The harness decides "no person", never the agent: its registry row answers
# `is_headless` (Claude Code's own attended variable, else `-p` / `--print`;
# Codex's `exec`). A headless chat started from inside another chat (an agent
# shelling out to `claude -p` or `codex exec`) is that chat's child: the
# harness process was launched from the parent's shell, so its own launch
# environment carries the parent's session variable (every harness puts it in
# the shells it starts). Where that cannot be read (no /proc) the hook's own
# environment names a parent of another harness; failing both, a harness
# process above this one says there is a parent Probe cannot name.
# ---------------------------------------------------------------------------


def _read_argv(pid: int) -> "list[str]":
    """A process's argv, or [] when unreadable: Linux /proc, the macOS kernel, else one `ps`, whose command
    line can only be split at spaces, so only its leading flags are kept."""
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as fh:
            return [part.decode("utf-8", "replace") for part in fh.read().split(b"\0") if part]
    except OSError:
        pass
    if os.path.isdir("/proc/self"):
        return []
    exact = _read_macos_argv(pid)
    if exact:
        return exact
    import subprocess  # noqa: PLC0415 -- only off Linux

    try:
        out = subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(pid)],  # noqa: S603,S607
                             capture_output=True, text=True, timeout=3, check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    # Split at spaces, a prompt's words read as arguments, and a subcommand can't be told from a prompt's first
    # word: keep only the leading flags (`claude -p` reads; `codex exec` reads as attended).
    words = out.split()
    first = next((at for at, word in enumerate(words[1:], 1) if not word.startswith("-")), len(words))
    return words[:first]


def _read_macos_argv(pid: int) -> "list[str]":
    """A process's argv as the macOS kernel holds it, each argument whole; [] elsewhere and when it refuses."""
    return _parse_macos_argv(_read_macos_start(pid))


def _read_macos_start(pid: int) -> bytes:
    """What a process was started with (sysctl `KERN_PROCARGS2`: its arguments, then its environment); b"" off
    macOS and when the kernel refuses (another person's process, or one that ended). The hooks' copy of this
    module cannot import `probe.foundation.service_api.procid.read_args`, its twin."""
    import sys  # noqa: PLC0415

    if sys.platform != "darwin":
        return b""
    try:
        import ctypes  # noqa: PLC0415

        sysctl = ctypes.CDLL("/usr/lib/libSystem.B.dylib").sysctl
        name = (ctypes.c_int * 3)(1, 49, pid)  # CTL_KERN, KERN_PROCARGS2
        size = ctypes.c_size_t(0)
        if sysctl(name, 3, None, ctypes.byref(size), None, ctypes.c_size_t(0)) != 0 or not size.value:
            return b""
        buffer = ctypes.create_string_buffer(size.value)
        if sysctl(name, 3, buffer, ctypes.byref(size), None, ctypes.c_size_t(0)) != 0:
            return b""
        return ctypes.string_at(buffer, size.value)
    except Exception:  # noqa: BLE001 -- a Python without ctypes: `ps` is asked instead
        return b""


def _split_macos_start(raw: bytes) -> "tuple[list[bytes], list[bytes]]":
    """`KERN_PROCARGS2`'s bytes as (arguments, what follows them): argc (an int), the exec path, its NUL padding,
    argc NUL-ended arguments, then the environment. ([], []) when malformed."""
    import sys  # noqa: PLC0415

    count = int.from_bytes(raw[:4], sys.byteorder)
    _path, ended, rest = raw[4:].partition(b"\0")
    parts = rest.lstrip(b"\0").split(b"\0")
    if not ended or not 0 < count <= len(parts):
        return [], []
    return parts[:count], parts[count:]


def _parse_macos_argv(raw: bytes) -> "list[str]":
    return [part.decode("utf-8", "replace") for part in _split_macos_start(raw)[0]]


def _parse_macos_environ(raw: bytes) -> "dict[str, str] | None":
    """The environment in `KERN_PROCARGS2`'s bytes: `NAME=value` strings, ended by an empty one. None when there
    is none: the kernel leaves it out for a program macOS protects."""
    out = {}
    for item in _split_macos_start(raw)[1]:
        if not item and not out:
            continue  # a process that renamed itself (node, titled `claude`) leaves empty ones before it
        if not item:
            break
        key, sep, value = item.partition(b"=")
        if sep:
            out[key.decode("utf-8", "replace")] = value.decode("utf-8", "replace")
    return out or None


def _get_harness_titles(row: object) -> "tuple[str, ...]":
    return tuple(t for t in (getattr(row, "binary", None), getattr(row, "process_title", None)) if t)


def _find_harness_pid(harness: object, env: "dict | os._Environ") -> "int | None":
    """The pid of the harness process running this hook: the variable it sets to its own pid
    (`pid_env`) for a harness that sets one, else the nearest ancestor titled as it is."""
    pid_env = getattr(harness, "pid_env", None)
    if pid_env:
        named = env.get(pid_env) or ""
        return int(named) if named.isascii() and named.isdigit() and int(named) > 1 else None
    titles = _get_harness_titles(harness)
    for pid, _start, title in _ancestors():
        if any(_titled(title, wanted) for wanted in titles):
            return pid
    return None


def _find_process_harness(harnesses: "tuple | list", pid: int, title: str, launched: "dict | None") -> list:
    """The harness row the process `pid` (titled `title`) runs, as a list of at most one: its title first, then the
    pid a harness put in its shells' `pid_env` (Claude Code run as `node .../cli.js` sets `CLAUDE_PID`), as
    `launched` carries it. A title wins: an inherited pid variable can name a process of another harness."""
    for row in harnesses:
        if any(_titled(title, wanted) for wanted in _get_harness_titles(row)):
            return [row]
    for row in harnesses:
        pid_env = getattr(row, "pid_env", None)
        if pid_env and launched and launched.get(pid_env) == str(pid):
            return [row]
    return []


def _find_chat_pid(harness: object, env: "dict | os._Environ") -> "int | None":
    """`_find_harness_pid`, and Cursor's, whose command is also installed as `agent`, a word any program may have:
    known by its folder."""
    names = _get_harness_titles(harness)
    return _find_harness_pid(harness, env) or next(
        (above for above, _start, title in _ancestors() if any(_titled(title, name) for name in names)
         or any(f"/{name}/" in word for word in _read_argv(above)[:4] for name in names)), None)


def find_chat_process(harness: object, env: "dict | None" = None) -> "dict | None":
    """From a hook: the chat's own process as a session's `owners` name one (`pid`, `start_time`); None where it cannot
    be told. A Mac's start is a date, joined with dashes here and with spaces there (`procid`). Never raises."""
    try:
        pid = _find_chat_pid(harness, os.environ if env is None else env)
        return next(({"pid": above, "start_time": start.replace("-", " ")} for above, start, _title in _ancestors() if above == pid), None)
    except Exception:  # noqa: BLE001 -- a hook must never break
        return None


def is_unattended(harness: object, env: "dict | None" = None) -> bool:
    """From a hook: does the chat's own process say that no person is with it? Its registry row's answer
    (`is_headless`); and one whose arguments are gone (Kimi Code renames itself, and its `-p` with it) has no person
    where it draws on no terminal. False where it cannot be told. Never raises."""
    try:
        values = os.environ if env is None else env
        pid = _find_chat_pid(harness, values)
        argv = _read_argv(pid) if pid is not None else []
        if harness.is_headless(argv, values):
            return True
        is_said = values.get(getattr(harness, "attended_env", None) or "") == "1"
        return bool(argv) and not any(argv[1:]) and not is_said and not _has_terminal(pid)
    except Exception:  # noqa: BLE001 -- a hook must never break; not told is attended
        return False


def _has_terminal(pid: int) -> bool:
    """Does the process write to a terminal (off Linux: does it have one)? True where it cannot be read."""
    if os.path.isdir("/proc/self"):
        try:
            return os.readlink(f"/proc/{pid}/fd/1").startswith(("/dev/pts/", "/dev/tty", "/dev/console"))
        except OSError:
            return True
    import subprocess  # noqa: PLC0415 -- only off Linux

    try:
        said = subprocess.run(["ps", "-o", "tty=", "-p", str(pid)],  # noqa: S603,S607
                              capture_output=True, text=True, timeout=3, check=False).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return True
    return not said.startswith("?")


def find_headless_start(
    session_id: str, harness: object, harnesses: "tuple | list", env: "dict | None" = None
) -> "dict | None":
    """From a hook at a chat's start: None when a person attends it (its harness's registry row,
    `harness.is_headless`), else `{"parent": <chat id> | None, "nested": bool}`: the chat it was
    started from, and whether it was started from inside one at all (`nested` with no `parent`: a
    chat Probe cannot name). `harness` is the current registry row, `harnesses` every row. Never raises."""
    try:
        values = os.environ if env is None else env
        pid = _find_harness_pid(harness, values)
        argv = _read_argv(pid) if pid is not None else []
        if not harness.is_headless(argv, values):
            return None
        own = getattr(harness, "session_env", None)
        launched = process_environ(pid) if pid is not None else None
        if launched is None and pid is not None:
            launched = _parse_macos_environ(_read_macos_start(pid))
        above = _ancestors(pid)[1:] if pid is not None else []
        found = next(((row, above_pid, start) for above_pid, start, title in above for row in _find_process_harness(
            harnesses, above_pid, title, launched)), None)
        nearest = found[0] if found is not None else None
        # The nearest harness above started this one: only its variable names the parent (an outer chat's
        # is inherited through it). With none in sight, any harness's variable.
        if nearest is not None:
            names = [nearest.session_env] if getattr(nearest, "session_env", None) else []
        else:
            names = [row.session_env for row in harnesses if getattr(row, "session_env", None)]
        # The launch environment names the parent whatever its harness; the hook's own has this
        # harness's variable set to this chat, so there only another harness's names one.
        source, wanted = (launched, names) if launched is not None else (values, [n for n in names if n != own])
        named = {source.get(name) for name in wanted} - {session_id}
        named = [parent for parent in named if valid_session_id(parent)]
        if named:
            # Two: a chat inside another, both gone from above this one. Which of them started it, nothing says.
            return {"parent": named[0] if len(named) == 1 else None, "nested": True}
        recorded = _read_process_record(found[1], found[2], nearest.id) if found is not None else None
        if recorded is not None and recorded != session_id:
            return {"parent": recorded, "nested": True}  # a harness that exports no id (Kimi Code): its hook's record
        # Its environment unread and only pid 1 above it: the shell that started it has ended, and nothing says
        # whether a chat ran that shell. Never opened, as with any parent Probe cannot name.
        is_orphan = pid is not None and launched is None and len(above) <= 1
        return {"parent": None, "nested": nearest is not None or is_orphan}
    except Exception:  # noqa: BLE001 -- a hook must never break; an unread start is attended
        return None

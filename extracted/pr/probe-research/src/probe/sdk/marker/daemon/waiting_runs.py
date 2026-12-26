#: `<sid>.waiting`: the runs of this chat that wait on this machine for its project (daemon-files-runs B4):
#: `{"runs": [{"ref", "name", "queue", "op", "offline"?}]}`, `op` the name of the run's queued create in
#: `<queue>/ops/`; `offline: true` for a `PROBE_MODE=offline` run's (only `probe sync` sends it, P25: no drain is
#: asked for it, and `probe session project set` fixes the project into its create and drops it). The SDK adds one once
#: the create is queued and the drain drops it when the run lands; an entry lives exactly as long as that op file:
#: one whose op is gone (landed, dead-lettered, discarded) reads as gone, and the session prune keeps the list while
#: one is queued. Its mtime is the hooks' fast path (D25).
WAITING_SUFFIX = ".waiting"


def get_waiting_path(session_id: str) -> Path:
    return sessions_dir() / (session_id + WAITING_SUFFIX)


#: Beside `<sid>.waiting`: the outage the agent was last told about (the hooks' `_daemon_down_notice`), as a key.
WAITING_TOLD_SUFFIX = WAITING_SUFFIX + "-told"


def get_waiting_told_path(session_id: str) -> Path:
    return sessions_dir() / (session_id + WAITING_TOLD_SUFFIX)


def get_outage_stamp(session_id: str) -> str:
    """What names this chat's current outage apart from an earlier one of the same reason: its lease's `expires_at`,
    which only a renew (the Probe daemon recording again) or a release moves; "" with no lease. A told key that holds
    it (`swap_waiting_told`) is told again after the lease renewed and lapsed, though no hook saw it healthy between."""
    lease = read_lease(session_id)
    if lease is None:
        return ""
    try:
        return repr(float(lease["expires_at"]))
    except (KeyError, TypeError, ValueError):
        return ""


def swap_waiting_told(session_id: str, key: str, should_create: bool = True) -> "str | None":
    """Put `key` in this chat's told file and return the key it held before ("" with none), under one lock, so a
    prompt hook and a tool hook firing at once never both read the old key and both tell the agent. `should_create`: False
    leaves no file where there was none (a healthy chat's prompt writes nothing). None when it can't read or write
    the file: nothing is told on a guess."""
    if not valid_session_id(session_id):
        return None
    told = get_waiting_told_path(session_id)
    if not should_create and not told.exists():
        return ""  # nothing to keep and nothing kept: no file, and no lock file either
    try:
        told.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None
    with _StateLock(session_id, told.with_name(told.name + ".lock")):
        try:
            last = told.read_text(encoding="utf-8")
        except FileNotFoundError:
            last = ""
        except OSError:
            return None
        if (last or should_create) and not _publish_atomically(told, key):
            return None
        return last


def _read_waiting_entries(session_id: str) -> "list[dict]":
    """Every well-formed entry of this chat's waiting list, its op queued or not; [] when none or unreadable."""
    if not valid_session_id(session_id):
        return []
    try:
        data = json.loads(get_waiting_path(session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    runs = data.get("runs") if isinstance(data, dict) else None
    return [entry for entry in runs if isinstance(entry, dict) and isinstance(entry.get("ref"), str)] \
        if isinstance(runs, list) else []


def _is_op_queued(entry: dict) -> bool:
    """The entry's create is still in its queue (`<queue>/ops/<op>`): the run still waits."""
    queue, op = entry.get("queue"), entry.get("op")
    if not isinstance(queue, str) or not queue or not isinstance(op, str) or os.path.basename(op) != op \
            or op in ("", ".", ".."):
        return False
    return os.path.isfile(os.path.join(queue, "ops", op))


def read_waiting_runs(session_id: str) -> "list[dict]":
    """This chat's runs waiting for its project, oldest first: the entries whose create is still queued."""
    return [entry for entry in _read_waiting_entries(session_id) if _is_op_queued(entry)]


def _save_waiting_runs(session_id: str, runs: "list[dict]") -> bool:
    path = get_waiting_path(session_id)
    if not runs:
        try:
            os.unlink(path)
            return True
        except FileNotFoundError:
            return True
        except OSError:
            return False
    return _publish_atomically(path, json.dumps({"runs": runs}) + "\n")


def _lock_waiting_list(session_id: str) -> "_StateLock":
    """One lock per chat's waiting list: jobs of one chat add and drains remove at once (a sweep's runs), and an
    unlocked read-change-publish would drop another's entry or bring back one that landed."""
    path = get_waiting_path(session_id)
    return _StateLock(session_id, path.with_name(path.name + ".lock"))


def add_waiting_run(session_id: str, ref: str, name: "str | None", queue: str, op: str,
                    is_offline: bool = False) -> bool:
    """Note a run whose create (`op`, its file name in `<queue>/ops/`) is queued to wait for this chat's project (the
    SDK); ``is_offline`` for a `PROBE_MODE=offline` run's (its entry says `offline`). Entries whose op is gone are dropped as it saves. True when it
    was noted; never raises."""
    try:
        if not valid_session_id(session_id):
            return False
        with _lock_waiting_list(session_id):
            runs = [entry for entry in read_waiting_runs(session_id) if entry.get("ref") != ref]
            entry = {"ref": ref, "name": name or ref, "queue": str(queue), "op": op}
            if is_offline:
                entry["offline"] = True
            noted = _is_op_queued(entry)  # a drain that landed it already: nothing waits
            if noted:
                runs.append(entry)
            return _save_waiting_runs(session_id, runs) and noted
    except Exception:  # noqa: BLE001 -- a note never costs the run
        return False


def remove_waiting_run(session_id: str, ref: str) -> bool:
    """Drop a run that landed (the drain), or one never queued (the SDK). True when nothing of it is left; never
    raises."""
    try:
        if not valid_session_id(session_id):
            return False
        with _lock_waiting_list(session_id):
            runs = read_waiting_runs(session_id)
            kept = [entry for entry in runs if entry.get("ref") != ref]
            return True if kept == runs else _save_waiting_runs(session_id, kept)
    except Exception:  # noqa: BLE001
        return False


def prune_waiting_runs(session_id: str) -> bool:
    """Drop the entries whose create is no longer queued (landed, dead-lettered or discarded by a path that never
    said so), the file with the last. True while a run of this chat still waits; never raises."""
    try:
        if not valid_session_id(session_id):
            return False
        with _lock_waiting_list(session_id):
            entries = _read_waiting_entries(session_id)
            kept = [entry for entry in entries if _is_op_queued(entry)]
            if kept != entries or (not kept and get_waiting_path(session_id).exists()):
                _save_waiting_runs(session_id, kept)
            return bool(kept)
    except Exception:  # noqa: BLE001
        return True


def list_waiting_sessions() -> "list[str]":
    """The chats with runs waiting on this machine for their project (a `<sid>.waiting` list), for the rescue sweep."""
    try:
        names = os.listdir(sessions_dir())
    except OSError:
        return []
    found = (name[:-len(WAITING_SUFFIX)] for name in names if name.endswith(WAITING_SUFFIX))
    return sorted(sid for sid in found if valid_session_id(sid))


def get_waiting_names(session_id: str) -> "list[str]":
    """The names of this chat's waiting runs, for the outage texts."""
    return [str(entry.get("name") or entry["ref"]) for entry in read_waiting_runs(session_id)]



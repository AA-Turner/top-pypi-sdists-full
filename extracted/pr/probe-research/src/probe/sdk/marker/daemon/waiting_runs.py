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


#: Nobody files a chat's waiting runs once its switch is off or read. Its own agent can, in an auto chat (it moves the
#: switch); else the person, from a terminal.
LEFT_WAITING = ("{count} of this chat still {wait} on this computer for its project: {names}. Nobody files {them} while "
                "Probe is {word}. ")
LEFT_WAITING_AUTO = (
    LEFT_WAITING + "Don't ask: file {them} yourself before you go on. Run `probe session state inline`, pick the project "
    "that fits best from `probe project list` (create one only if none fits), run `probe session project set <project>`, "
    "then `probe session state {back}`.")
LEFT_WAITING_MANUAL = LEFT_WAITING + "To send {them}, run in a terminal: `{command}`."
LEFT_WAITING_AGENT_MANUAL = (
    "Runs of this chat are left waiting. Don't ask and don't switch: the switch is the researcher's. End your reply to "
    "the researcher with this line, as written: \"{line}\""
)


def make_filing_command(session_id: str) -> str:
    """What sends this chat's waiting runs, from any terminal, open or closed."""
    return "probe session project set <project> --session " + session_id


def should_agent_file(session_id: str) -> bool:
    """Are the runs this chat's switch leaves waiting its agent's to file? In an auto chat, unless the person asked for
    the move (`--manual`): then the switch is theirs, and so is the line. Nor once the chat has a project: what still
    waits then is another account's (`is_op_unfiled`), which no command of this agent's files."""
    move = load_agent_move(session_id)
    return is_auto_chat(session_id) and not (move is not None and move["directed"]) and read_run_home(session_id) is None


#: On a run's queued create: the chat's project (`get_session_home_mark`) found set for another Probe server or team.
HOME_TRIED_KEY = "home_tried"


def get_session_home_mark(record: "dict | None") -> "str | None":
    """A chat's project record (`read_run_home`) as one comparable string, or None while unset: a drain that held a run
    for it, and the rescue sweep, look again only once it changed (a project set for another server or team stays as
    unusable as it was)."""
    return None if record is None else json.dumps(record, sort_keys=True, default=str)


def is_op_unfiled(op: dict, record: "dict | None") -> bool:
    """Does a waiting run's queued create (`op`) have no project, and none coming: its chat has none (`record`), or one
    found set for another Probe server or team? Any other run is on its way."""
    if (op.get("create") or {}).get("project"):
        return False
    return record is None or op.get(HOME_TRIED_KEY) == get_session_home_mark(record)


def find_unfiled_runs(session_id: str) -> "list[dict]":
    """This chat's waiting runs that nothing sends until someone files them (`is_op_unfiled`)."""
    record, unfiled = read_run_home(session_id), []
    for entry in read_waiting_runs(session_id):
        try:
            is_unfiled = is_op_unfiled(json.loads(Path(entry["queue"], "ops", entry["op"]).read_text("utf-8")), record)
        except (OSError, ValueError, AttributeError):  # unreadable: it waits as its chat does
            is_unfiled = record is None
        if is_unfiled:
            unfiled.append(entry)
    return unfiled


def make_left_waiting_line(session_id: str, state: "str | None") -> "str | None":
    """THE line for a chat whose switch is now `state` (off or read) while runs of it still wait for its project: its
    agent's where the agent files them (`should_agent_file`), else the person's. None when none wait, all are on their
    way (`find_unfiled_runs`) or the list can't be read. Never raises: the switch has moved."""
    try:
        if state not in (STATE_OFF, STATE_READ_ONLY):
            return None
        names = [str(entry.get("name") or entry["ref"]) for entry in find_unfiled_runs(session_id)]
        if not names:
            return None
        is_one = len(names) == 1
        text = LEFT_WAITING_AUTO if should_agent_file(session_id) else LEFT_WAITING_MANUAL
        return text.format(count="1 run" if is_one else "%d runs" % len(names), wait="waits" if is_one else "wait",
                           them="it" if is_one else "them", names=quote_run_names(names),
                           word="off" if state == STATE_OFF else "read-only", back=state_label(state),
                           command=make_filing_command(session_id))
    except Exception:  # noqa: BLE001 -- a line never costs the move
        return None


def make_left_waiting_agent_text(session_id: str, line: str) -> str:
    """`line` (`make_left_waiting_line`) as the chat's agent hears it: its own, or the person's to pass on."""
    return line if should_agent_file(session_id) else LEFT_WAITING_AGENT_MANUAL.format(line=line)


def _get_changed_at(session_id: str) -> "float | None":
    """When the switch came to the state it holds: the same state written again (one typed `/probe off` seen in two
    shapes) is no change."""
    changed = None
    for at, state in reversed(load_state_moves(session_id)):
        if changed is not None and state != changed[1]:
            break
        changed = (at, state)
    return changed[0] if changed else None


def claim_left_waiting(session_id: str) -> "bool | None":
    """Mark the line said for this change of the switch, and of whose it is; True for the first to say it, None when it
    can't be marked."""
    key = "left|%s|%s" % (_get_changed_at(session_id), "agent" if should_agent_file(session_id) else "person")
    last = swap_waiting_told(session_id, key)
    return None if last is None else last != key


def take_left_waiting_text(session_id: str) -> "str | None":
    """For a hook, when the switch may have moved with nobody told (the agent's own command, whose answer it reads as
    data; its inline that ended; Probe staff lowered it): the agent's text once per switch change, "" when it was said, None
    when no run is left waiting."""
    line = make_left_waiting_line(session_id, session_state(session_id))
    if line is None:
        return None
    return make_left_waiting_agent_text(session_id, line) if claim_left_waiting(session_id) else ""


def is_chat_recording(session_id: str) -> bool:
    """Does Probe still record this chat, as far as this computer can tell, so its waiting runs get a project by
    themselves? On with its Probe daemon up, or inline and recorded now. False for off, read, closed or unknown."""
    state = session_state(session_id)
    if state == STATE_DAEMON:
        return not is_read_only_seat() and get_daemon_outage(session_id, state) is None
    return state == STATE_FULL and is_inline(session_id, state) and _is_recorded_now(session_id)

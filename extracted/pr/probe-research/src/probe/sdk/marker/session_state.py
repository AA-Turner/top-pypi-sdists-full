def session_state(session_id: str) -> "str | None":
    """This conversation's state, or None when nobody has decided yet.

    MIGRATION LIVES HERE, and it is the most consequential rule in the switch.
    A legacy `off` marker was written by somebody who meant "stop recording,
    keep searching" -- the switch has never gated reads. That is the new
    `read-only` exactly. Mapping it to the new `off` would retroactively take
    away reads they never gave up, so it maps to `read-only` and the hard `off`
    is reachable only from an explicit new-format write.

        .state = full | daemon | read-only | off  ->  that
        .tracking = "on"                  ->  full
        .tracking = "off"                 ->  read-only
        <sid>.off present                 ->  read-only
        nothing                           ->  None (undecided)
    """
    if not valid_session_id(session_id):
        return None
    try:
        raw = state_path(session_id).read_text(encoding="utf-8").strip().lower()
        if raw in STATES:
            return raw
    except OSError:
        pass
    # No canonical file: fall back to the legacy spellings and MIGRATE them.
    # Read those directly rather than through `tracking_signal`, which now
    # consults `.state` first and would re-walk a file we just missed.
    legacy = _legacy_tracking_value(session_id)
    if legacy == "on":
        return STATE_FULL
    if legacy == "off":
        return STATE_READ_ONLY
    return STATE_READ_ONLY if _legacy_off_path(session_id).is_file() else None


def _publish_atomically(path: Path, content: str) -> bool:
    """Write `content` to `path` so no reader can ever see it half-written.

    A plain `write_text` truncates first, so a concurrent reader -- and there is
    always one, the status line renders on every turn -- can observe an EMPTY
    marker and resolve it as "no decision". Write to a unique temp and
    `os.replace`, which is atomic on POSIX and on Windows.

    `os.replace`, not `os.link`: this is a LAST-WRITER-WINS file, unlike the
    exclusive publish in `set_session_state_if_absent`, which must fail rather
    than overwrite.
    """
    tmp = "%s.tmp-%d-%d" % (str(path), os.getpid(), time.time_ns())
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600)
    except OSError:
        return False
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.replace(tmp, path)
        return True
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        return False


def _write_compat_tracking(session_id: str, state: str) -> None:
    """Leave older clients a value they cannot misread. Best effort.

    `full` -> on; `read-only` and `off` -> off. Both non-recording states project
    to `off` because that is the strongest thing a two-valued reader can be told,
    and it is TRUE of both: neither records. Failure here is not fatal -- the
    canonical file already landed -- but it is the difference between an old CLI
    reading an opt-out and an old CLI inventing consent.
    """
    if _publish_atomically(
        tracking_signal_path(session_id), "on\n" if state in RECORDING_STATES else "off\n"
    ):
        try:
            _legacy_off_path(session_id).unlink(missing_ok=True)
        except OSError:
            pass


def _legacy_tracking_value(session_id: str) -> "str | None":
    """The two-valued file's raw decision, or None. Never consults `.state`."""
    try:
        value = tracking_signal_path(session_id).read_text(encoding="utf-8").strip().lower()
    except OSError:
        return None
    return value if value in ("on", "off") else None


def set_session_state(
    session_id: str, state: str, now: "float | None" = None, *, explicit: bool = True
) -> bool:
    """Record the decision. True when the move landed: the canonical file reads `state`, or, while the team's
    daemon allowance is spent, its inline equivalent (`get_budget_inline_state`; `is_budget_inline` checks it).

    Every switch move goes through here, so this is also where an inline stretch
    (`switch_to_inline`) ends, at `now` (default: the clock): its interval is
    logged BEFORE the state reopens recording, and a failed log keeps the
    marker, closed, rather than handing the stretch back to the daemon. When
    neither can be written the move does not happen (False).

    `explicit` (every caller but automation): the researcher chose it, so the
    source becomes `explicit`. Automation that only follows a default
    (`explicit=False`, an `on` session following its profile) keeps a
    `default` source a default."""
    if not valid_session_id(session_id) or state not in STATES:
        return False
    with _StateLock(session_id):
        return _set_session_state_locked(session_id, state, now, explicit=explicit) is not None


def _set_session_state_locked(session_id: str, state: str, now: "float | None", *, explicit: bool) -> "str | None":
    """`set_session_state`'s move, with the session's `_StateLock` already held. The state STORED, or None when
    nothing moved: while the team's daemon allowance is spent a daemon move lands inline instead
    (`get_budget_inline_state`), and one into the stretch the chat already sits in leaves that stretch open."""
    budget = get_budget_inline_state(session_id, state)
    stored = state if budget is None else budget
    opens = budget is not None and not is_budget_inline(session_id, state)
    previous = _load_inline_text(session_id) if opens else None
    try:
        marker, is_unreadable = _load_inline_marker(session_id), False
    except OSError:
        if state == STATE_DAEMON:
            return None  # its stretch cannot be logged, so the daemon would record it again
        # A move that stops recording always works: the marker stays, and no budget one replaces it.
        marker, is_unreadable, budget, stored, opens = None, True, None, state, False
    if budget is None:
        keep = _close_inline(session_id, marker, now)
        if keep is None:
            return None
        keep = keep or is_unreadable
    elif opens and not _log_replaced_stretch(session_id, marker, now):
        return None  # a stretch whose log could not be written is never overwritten; nothing moved
    was_default = not explicit and state_source(session_id) == SOURCE_DEFAULT
    if opens and not _publish_budget_marker(session_id, state, budget, now):
        return None
    if not _set_state_unlocked(session_id, stored, now):
        if opens:
            _restore_inline_text(session_id, previous)
        return None
    if budget is None and not keep:
        _remove_inline_marker(session_id)
    if explicit:
        _publish_atomically(state_source_path(session_id), SOURCE_EXPLICIT + "\n")
        _save_kept_out(session_id, state)
        # Anyone's explicit move ends the agent's: the agent's own setter stamps it again (`set_state_by_agent`).
        _remove_agent_move(session_id)
    elif was_default:
        # Rewritten AFTER the state, so the source is not older than it.
        _publish_atomically(state_source_path(session_id), SOURCE_DEFAULT + "\n")
    return stored


def lower_session_state(session_id: str, state: str) -> "bool | None":
    """Move `session_id` to `state` only when its switch is louder than that, read
    and written under the session's own lock, so a switch the person moves at the
    same moment is compared against, never overwritten by a louder value (an
    explicit choice, as `set_session_state`). True: it moved; None: it was not
    louder (nothing to do); False: the write failed."""
    if not valid_session_id(session_id) or state not in STATES:
        return False
    with _StateLock(session_id):
        if not louder(session_state(session_id), state):
            return None
        return _set_session_state_locked(session_id, state, None, explicit=True) is not None and session_state(session_id) == state


def _set_state_unlocked(session_id: str, state: str, now: "float | None" = None) -> bool:
    is_first = session_state(session_id) is None and _log_first_state(session_id, state)
    if not is_first:
        _save_missed_move(session_id)
    if not _publish_atomically(state_path(session_id), state + "\n"):
        return False
    if not is_first:
        at = _get_moved_at(session_id) if now is None else now
        _log_state_move(session_id, state, time.time() if at is None else at)
    _write_compat_tracking(session_id, state)
    return True


#: The log of the switch's moves, one `{"at", "state"}` line each: by it the daemon knows which lines of the chat were
#: said under which state, whenever it reads them. `.state` alone says only when it was last written.
STATE_LOG_SUFFIX = ".state-log"


def get_state_log_path(session_id: str) -> Path:
    return state_path(session_id).with_suffix(STATE_LOG_SUFFIX)


def _get_moved_at(session_id: str) -> "float | None":
    try:
        return state_path(session_id).stat().st_mtime
    except OSError:
        return None


def _log_state_move(session_id: str, state: str, at: float) -> None:
    """After the switch is written: `load_state_moves` finds a move that did not land here. A leading newline, as
    `_log_inline_interval`'s. A log that takes no more lines is written anew."""
    data = "\n" + json.dumps({"at": at, "state": state}) + "\n"
    path = get_state_log_path(session_id)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(path), os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
        try:
            if os.write(fd, data.encode("utf-8")) == len(data):
                return
        finally:
            os.close(fd)
    except OSError:
        pass
    kept = "".join(json.dumps({"at": then, "state": was}) + "\n" for then, was in _load_logged_moves(session_id))
    _publish_atomically(path, kept + data)


def _log_first_state(session_id: str, state: str) -> bool:
    """Log the chat's first state, `at` 0: no other came before it. BEFORE the switch is written, so that nobody takes it
    for a move of a chat that had another. False when the log knows a later move; a first state whose writer was stopped
    before the switch was written gives way."""
    if any(at for at, _was in _load_logged_moves(session_id)):
        return False
    _log_state_move(session_id, state, 0.0)
    return True


def _load_logged_moves(session_id: str) -> "list[tuple[float, str]]":
    """The log's `(at, state)` lines, in the order they were written."""
    moves: "list[tuple[float, str]]" = []
    try:
        lines = get_state_log_path(session_id).read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return moves
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        at = _finite(row.get("at")) if isinstance(row, dict) else None
        if at is not None and row.get("state") in STATES:
            moves.append((at, row["state"]))
    return moves


def _get_missed_move(session_id: str, logged: "list[tuple[float, str]]") -> "tuple[float, str] | None":
    """The move that left `.state` as it is, when `logged` (read before it) does not end with it: its writer was an older
    client, or was stopped between its two writes. It counts from when the switch was written."""
    try:
        with open(state_path(session_id), encoding="utf-8") as handle:  # one file for both: a move replaces it
            at, state = os.fstat(handle.fileno()).st_mtime, handle.read().strip().lower()
    except (OSError, ValueError):
        return None
    if state not in STATES or (logged and logged[-1][1] == state):
        return None
    return at, state


def _save_missed_move(session_id: str) -> None:
    """Log the switch's last move when its writer did not. With the chat's `_StateLock` held."""
    missed = _get_missed_move(session_id, _load_logged_moves(session_id))
    if missed is not None:
        _log_state_move(session_id, missed[1], missed[0])


def load_state_moves(session_id: str) -> "list[tuple[float, str]]":
    """Every move of the switch this machine knows of, `(at, state)`, in the order they were made: a clock set back
    leaves a later move with an earlier `at`. A move nobody logged is logged now, before the next one hides it."""
    if not valid_session_id(session_id):
        return []
    logged = _load_logged_moves(session_id)
    if _get_missed_move(session_id, logged) is None:
        return logged
    with _StateLock(session_id):
        _save_missed_move(session_id)
        logged = _load_logged_moves(session_id)
        missed = _get_missed_move(session_id, logged)
    return logged if missed is None else [*logged, missed]


def daemon_session(session_id: str, source: "str | None" = None) -> bool:
    """Does the Probe daemon record and read for this session (the wizard's "Who
    records")? The lean plugin's `<sid>.profile` mark decides when present; without
    one, the machine's setting for the coding agent (`recorder`) does."""
    marked = session_profile(session_id)
    if marked is not None:
        return marked == RECORDER_DAEMON
    return recorder(source) == RECORDER_DAEMON if source else False


def is_daemon_mode(session_id: str, state: "str | None" = None) -> bool:
    """Does the Probe daemon read or record for this chat NOW? A stored `daemon`, or
    `read-only` in a chat the lean plugin started (`<sid>.profile`) that is not
    inline (its reader runs). The service starts a daemon worker for nothing else
    (`tap/companion_supervisor.wanted`), so every other chat that reads or records
    is the agent's own: inline, whatever `recorder` says for new chats. None runs for a read-only seat."""
    if is_read_only_seat():
        return False
    if state is None:
        state = session_state(session_id)
    if state == STATE_DAEMON:
        return True
    return (state == STATE_READ_ONLY and session_profile(session_id) == RECORDER_DAEMON
            and not is_inline(session_id, state))


def on_state(session_id: str, source: "str | None" = None) -> str:
    """What `on` is STORED as in this session: `daemon` where the daemon records
    (`daemon_session`), else `full`. The one place the switch's `on` meets the
    wizard's "Who records"."""
    return STATE_DAEMON if daemon_session(session_id, source) else STATE_FULL


def switch_target(session_id: str, state: str, source: "str | None" = None) -> "str | None":
    """The state a switch move to `state` STORES, or None for a move the switch
    does not make. `full` is `on` and resolves by `on_state`; `read-only` and
    `off` are themselves. `daemon` asked for BY NAME is the one refusal (None):
    the caller answers `DAEMON_SWITCH_REFUSAL`."""
    if state == STATE_FULL:
        return on_state(session_id, source)
    return state if state in SWITCH_STATES else None


def seed_state(session_id: str, default: str, source: "str | None" = None) -> str:
    """The state a NEW session starts at from `default`: `on` (and a `daemon`
    default stored before the switch lost that position) is stored by who records
    (`on_state`); `read-only` and `off` are themselves. Every path where Probe's
    hooks start the chat uses it -- the session-start hook, and `probe session
    initialize` for pi. A chat they never started seeds by `seed_inline`."""
    if default in (STATE_FULL, STATE_DAEMON):
        return on_state(session_id, source)
    return default


def profile_path(session_id: str) -> Path:
    """`<sid>.profile`: `daemon` when the lean daemon-profile plugin started this
    session (daemon reads), so a command run OUTSIDE the agent -- `probe session
    track --session <sid>` from a terminal -- still knows its `on` is `daemon`."""
    return state_path(session_id).with_suffix(".profile")


def session_profile(session_id: str) -> "str | None":
    if not valid_session_id(session_id):
        return None
    try:
        return profile_path(session_id).read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def forget_session_switch(session_id: str) -> bool:
    """Drop this conversation's switch (every spelling of it) and its daemon-profile mark: it reads as
    undecided again, which no gate refuses. A switch to Runs only does it for every chat (agent-prompt
    install D31): no chat stays on a daemon or read-only profile no plugin will ever move again.
    True when none of them is left."""
    if not valid_session_id(session_id):
        return False
    with _StateLock(session_id):
        is_gone = True
        for path in (state_path(session_id), tracking_signal_path(session_id), _legacy_off_path(session_id),
                     state_source_path(session_id), profile_path(session_id), get_moved_by_path(session_id)):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                is_gone = False
        return is_gone


def mark_session_profile(session_id: str, profile: str) -> None:
    """Best effort: the lean plugin marks its sessions at SessionStart."""
    if not valid_session_id(session_id):
        return
    path = profile_path(session_id)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name("%s.tmp-%d" % (path.name, os.getpid()))
        tmp.write_text(profile, encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# WHO SET THE STATE
# ---------------------------------------------------------------------------
#
# Whether the session's state came from a DEFAULT or the researcher chose it
# (`state_source`; `probe session status` says which). One file beside
# `<sid>.state`, whose bytes never change:
#
#     <sid>.state-source   `explicit` | `default`
#
# EXPLICIT is a typed `/probe ...`, `probe session state ...` and the environment
# override. DEFAULT is the machine's (the
# wizard's) setting and the shipped one. A MISSING or unreadable source reads
# explicit: an older client wrote that state, and what we cannot prove was a
# default is never called one. A `default` older than the state it describes
# reads explicit too: a writer that does not know this file (an older plugin's
# guard) moved the state after the seed.
#
# An older CLI may have left a `<sid>.auto-pause` beside it (its ML gate's
# pause): nothing reads it, and `prune` takes it with the session's other files.

STATE_SOURCE_SUFFIX = ".state-source"
SOURCE_EXPLICIT = "explicit"
SOURCE_DEFAULT = "default"
#: How much newer `.state` may be than a `default` source and still be the seed's
#: own write (the seed claims the source a moment BEFORE it publishes the state).
_SOURCE_SLACK_S = 2.0


def state_source_path(session_id: str) -> Path:
    return sessions_dir() / (session_id + STATE_SOURCE_SUFFIX)


def default_is_explicit(source: str) -> bool:
    """Is a default `resolve_state_default` resolved (its diagnostic `source`)
    the researcher's own explicit setting? The environment override is; the
    machine file and the shipped value are not."""
    return source == "environment"


def seed_source(source: str) -> str:
    """The source a seed records for a default `resolve_state_default` resolved
    from `source` (its diagnostic second value)."""
    return SOURCE_EXPLICIT if default_is_explicit(source) else SOURCE_DEFAULT


#: `probe session status`'s word for a session with no source file (an older
#: client seeded it). It reads explicit everywhere else.
SOURCE_UNRECORDED = "unrecorded"


def state_source_label(session_id: str) -> str:
    """`state_source`, or `unrecorded` when no source file exists: what
    `probe session status` prints. Behaviour is unchanged (it counts as explicit)."""
    if not valid_session_id(session_id) or not state_source_path(session_id).exists():
        return SOURCE_UNRECORDED
    return state_source(session_id)


def state_source(session_id: str, sessions: "Path | None" = None) -> str:
    """`default` when the session's state is provably a seeded default, else
    `explicit` (see the block above). `sessions`: another sessions folder (a
    registrant's), this process's when None."""
    if not valid_session_id(session_id):
        return SOURCE_EXPLICIT
    folder = sessions_dir() if sessions is None else sessions
    path = folder / (session_id + STATE_SOURCE_SUFFIX)
    try:
        raw = path.read_text(encoding="utf-8").strip()
        claimed = path.stat().st_mtime
    except (OSError, ValueError):  # unreadable or not text: never called a default
        return SOURCE_EXPLICIT
    if raw != SOURCE_DEFAULT:
        return SOURCE_EXPLICIT
    try:
        moved = (folder / (session_id + ".state")).stat().st_mtime
    except OSError:
        return SOURCE_DEFAULT  # the seed claimed the source and is about to publish
    return SOURCE_EXPLICIT if moved > claimed + _SOURCE_SLACK_S else SOURCE_DEFAULT


def _claim_source(session_id: str, source: str) -> bool:
    """Write `source` only when no source exists yet, so a writer that got there first keeps its claim:
    the seed's `default`, claimed BEFORE it publishes the state, and `repair_switch`'s `explicit`."""
    path = state_source_path(session_id)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600)
    except OSError:
        return False
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            fh.write(source + "\n")
        return True
    except OSError:
        return False


def _drop_source(session_id: str) -> None:
    try:
        state_source_path(session_id).unlink()
    except OSError:
        pass


# ---------------------------------------------------------------------------
# THE AGENT MOVED IT, AND THE CHATS KEPT OUT (fixes-1107b T2/T3, PR B)
# ---------------------------------------------------------------------------
#
#     <sid>.moved-by            {"by": "agent", "at": <epoch>, "state": <stored state> | "inline", "told": bool}
#     <state>/probe/kept-out/<sid>    `off` | `read-only`
#
# `moved-by`: the agent moved this chat's switch (`session state <target> --manual`, after the
# person asked). It stands only while the switch is where the agent put it and nothing wrote it
# since (a typed `/probe`, pi, an older client: a `.state` newer than it). The Stop hook tells the
# person once (`told`).
# `kept-out`: a chat someone switched to read or off on purpose (any explicit move: a typed
# `/probe` too); a move back on lets it in again. Outside the session files, so Runs only
# (`forget_session_switch`) and `prune` never drop it: the past-work import and the missed-chats
# offer skip these chats (`service.sessions.capture_gate.is_kept_out`).

MOVED_BY_SUFFIX = ".moved-by"
MOVED_BY_AGENT = "agent"
#: `moved-by`'s state for `session state inline` (stored `full` plus the inline marker).
MOVED_TO_INLINE = "inline"
KEPT_OUT_DIRNAME = "kept-out"


def get_moved_by_path(session_id: str) -> Path:
    return sessions_dir() / (session_id + MOVED_BY_SUFFIX)


def save_agent_move(session_id: str, state: str, now: "float | None" = None, *, is_auto: bool = False,
                    is_directed: bool = False) -> bool:
    """Record that the agent moved this chat to `state` (a stored state, or MOVED_TO_INLINE) just now.
    `is_auto`: the chat was in auto (`is_auto_chat`), so it stays there, and the Stop hook says nothing
    (the agent's own line says it). `is_directed`: the person asked for exactly this (`--manual`)."""
    if not valid_session_id(session_id) or state not in STATES + (MOVED_TO_INLINE,):
        return False
    stamp = {"by": MOVED_BY_AGENT, "at": time.time() if now is None else now, "state": state, "told": is_auto,
             "auto": is_auto, "directed": is_directed}
    return _publish_atomically(get_moved_by_path(session_id), json.dumps(stamp) + "\n")


def load_agent_move(session_id: str) -> "dict | None":
    """`{"state", "at", "told", "auto", "directed"}` while the agent's move still stands, else None. An older client's
    stamp says no `directed`: False."""
    if not valid_session_id(session_id):
        return None
    try:
        stamp = json.loads(get_moved_by_path(session_id).read_text(encoding="utf-8"))
        moved = state_path(session_id).stat().st_mtime
    except (OSError, ValueError):
        return None
    at = _finite(stamp.get("at")) if isinstance(stamp, dict) else None
    if at is None or stamp.get("by") != MOVED_BY_AGENT or moved > at + _SOURCE_SLACK_S:
        return None
    current = session_state(session_id)
    target = stamp.get("state")
    stands = is_inline(session_id, current) if target == MOVED_TO_INLINE else current == target
    if not stands:
        return None
    return {"state": target, "at": at, "told": stamp.get("told") is True, "auto": stamp.get("auto") is True,
            "directed": stamp.get("directed") is True}


def is_auto_chat(session_id: str, config: "dict | None" = None) -> bool:
    """Does the main agent set this chat's switch (probe auto mode)? The machine is in auto and
    the researcher has not set it in this chat: undecided, still its seeded default, or where the
    agent put it while in auto. A typed `/probe` (a newer `.state`, an explicit source) ends it.
    `config`: a caller's config (the service renders for its callers), this process's when None."""
    if not valid_session_id(session_id) or not is_auto_machine(config):
        return False
    if session_state(session_id) is None or state_source(session_id) == SOURCE_DEFAULT:
        return True
    move = load_agent_move(session_id)
    return move is not None and move["auto"]


#: Who sets an auto machine's chat's switch (`get_switch_holder`): its agent (`is_auto_chat`), or the researcher, who
#: took it (a typed `/probe`, a terminal, pi's command).
HOLDER_AGENT, HOLDER_RESEARCHER = "agent", "researcher"


def get_switch_holder(session_id: str) -> "str | None":
    """Who sets this chat's switch on an auto machine (`HOLDER_AGENT` or `HOLDER_RESEARCHER`), or None on a manual
    machine (no auto mode to tell apart). One config read, as `is_auto_chat`'s."""
    config = _read_config()
    if not valid_session_id(session_id) or not is_auto_machine(config):
        return None
    return HOLDER_AGENT if is_auto_chat(session_id, config) else HOLDER_RESEARCHER


# ---------------------------------------------------------------------------
# THE SWITCH, AS EVERY WRITE REPORTS IT (`X-Probe-Agent-Switch`)
# ---------------------------------------------------------------------------
#
# The server keeps the newest report on the session's activity row
# (app/capture/sessions/switch_report.py), so "is this chat inline, and who put it
# there" is a query rather than an inference. `by`, the last move:
#   person      a typed `/probe ...` / `probe session state` (the environment override too)
#   agent       the agent, when the person asked (`--manual`)
#   auto        the agent, in probe auto mode
#   default     the machine's (the wizard's) or the shipped default; nobody moved it
#   unrecorded  an older client wrote the state and left no source

SWITCH_BY_PERSON = "person"
SWITCH_BY_AGENT = "agent"
SWITCH_BY_AUTO = "auto"
SWITCH_BY_DEFAULT = "default"
SWITCH_BY_UNRECORDED = "unrecorded"


def _load_last_move(session_id: str) -> "tuple[str, float | None]":
    move = load_agent_move(session_id)
    if move is not None:
        return (SWITCH_BY_AUTO if move["auto"] else SWITCH_BY_AGENT), move["at"]
    source = state_source_label(session_id)
    by = {SOURCE_DEFAULT: SWITCH_BY_DEFAULT, SOURCE_UNRECORDED: SWITCH_BY_UNRECORDED}.get(source, SWITCH_BY_PERSON)
    try:
        return by, state_path(session_id).stat().st_mtime
    except OSError:
        return by, None


def switch_report(session_id: str) -> "dict | None":
    """`{"state", "control", "by", "recorder", "at"}` for this chat, or None when this machine holds
    no switch for it (undecided, or a remote job's forwarded chat: never a guessed default). `state`: on | read |
    off | daemon | inline (the agent holds a daemon chat); `control`: auto | manual (`is_auto_chat`);
    `by`: the last move (above); `recorder`: who reads and records now (`is_daemon_mode`); `at`: epoch
    seconds of that move. Never raises."""
    if not valid_session_id(session_id):
        return None
    try:
        stored = session_state(session_id)
        if stored is None:
            return None
        by, at = _load_last_move(session_id)
        return {
            "state": INLINE_WORD if is_inline(session_id, stored) else STATE_LABELS.get(stored, str(stored)),
            "control": CONTROL_AUTO if is_auto_chat(session_id) else CONTROL_MANUAL,
            "by": by,
            "recorder": RECORDER_DAEMON if is_daemon_mode(session_id, stored) else RECORDER_AGENT,
            "at": at,
        }
    except Exception:
        return None


#: An auto chat's first researcher prompt has had its line (`claim_first_prompt`); its first run its note.
AUTO_PROMPTED_SUFFIX, RUN_NOTED_SUFFIX = ".auto-prompted", ".run-noted"
#: A run created from an auto chat that is off or read (the SDK, `probe exec`, `run start`), once per chat
#: (`claim_run_note`). A run never moves the switch (a platform test logs its runs, stays off; Richard 2026-11-17).
RUN_LAUNCH_NOTE = (
    "Probe is {state} for this chat; your run is still logged. If this is ML work, run `probe session state on`."
)


def _claim_once(session_id: str, suffix: str) -> bool:
    """True the first time per chat and suffix. Created exclusively, so two processes never both claim it; an
    unwritable folder claims nothing."""
    if not valid_session_id(session_id):
        return False
    path = sessions_dir() / (session_id + suffix)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        os.close(os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    except OSError:
        return False
    return True


def claim_first_prompt(session_id: str) -> bool:
    """True once per chat: the first researcher prompt of an auto chat (the hook's first line,
    `AUTO_FIRST_PROMPT_LINE`); an unwritable folder claims nothing (the plain state line goes instead)."""
    return _claim_once(session_id, AUTO_PROMPTED_SUFFIX)


#: A chat the researcher took on an auto machine: the switch change its agent was last told of (`claim_manual_line`),
#: as this file's mtime set to the `.state` file's; a compaction drops it (`forget_manual_line`). It holds the claim's
#: own id: two claims of one switch change (one per compaction) carry the same mtime, never the same id.
MANUAL_TOLD_SUFFIX = ".manual-told"


def claim_manual_line(session_id: str) -> "str | None":
    """The claim's id (`get_manual_line_claim` reads it back) once per change of this chat's switch and once more after
    a compaction: the researcher's state line (`MANUAL_STATE_LINE`) is due. None otherwise."""
    return _claim_switch_change(session_id, MANUAL_TOLD_SUFFIX)


#: The switch change this chat's agent was last told of beside its own first lookup in it (`claim_own_lookup_note`).
OWN_LOOKUP_TOLD_SUFFIX = ".own-lookup-told"


def claim_own_lookup_note(session_id: str) -> bool:
    """True once per change of this chat's switch: `OWN_LOOKUP_NOTE` is due."""
    return _claim_switch_change(session_id, OWN_LOOKUP_TOLD_SUFFIX) is not None


def _claim_switch_change(session_id: str, suffix: str) -> "str | None":
    """An id once per change of this chat's switch (its `.state` mtime), kept as the mtime of `<sid><suffix>`; None when
    that change was claimed: two stats. An unwritable folder or a chat with no `.state` claims nothing."""
    if not valid_session_id(session_id):
        return None
    try:
        changed = state_path(session_id).stat().st_mtime_ns
    except OSError:
        return None
    told = sessions_dir() / (session_id + suffix)
    try:
        if told.stat().st_mtime_ns == changed:
            return None
    except OSError:
        pass  # never told in this chat, or since its compaction
    claim = os.urandom(8).hex()
    # Named by the claim too: hook routes run on threads of one process, and a shared name lets one claim's replace
    # publish another's id (or fail), so a caller could return an id the mark does not hold.
    partial = "%s.%d.%s.tmp" % (told, os.getpid(), claim)
    try:
        with open(partial, "w", encoding="utf-8") as handle:
            handle.write(claim)
        os.utime(partial, ns=(changed, changed))
        os.replace(partial, told)  # its id and its mtime land together
    except OSError:
        try:
            os.unlink(partial)
        except OSError:
            pass
        return None
    return claim


def get_manual_line_claim(told: "str | os.PathLike[str]") -> "str | None":
    """The id of the claim a told mark (`claim_manual_line`) holds now, None without one (a mark from before ids
    holds none). A receipt's give-back deletes the mark only while it still holds that receipt's claim."""
    try:
        with open(told, encoding="utf-8") as handle:
            return handle.read(64).strip() or None
    except (OSError, ValueError):
        return None


def forget_manual_line(session_id: str) -> None:
    """A compaction took the researcher's state line out of the agent's context: the next prompt says it again."""
    if valid_session_id(session_id):
        try:
            (sessions_dir() / (session_id + MANUAL_TOLD_SUFFIX)).unlink()
        except OSError:
            pass


def claim_run_note(session_id: str) -> "str | None":
    """A run created in an auto chat that is off or read: the state's word the first time in this chat
    (`RUN_LAUNCH_NOTE` names it), else None."""
    state = session_state(session_id) if valid_session_id(session_id) and is_auto_chat(session_id) else None
    if state not in (STATE_OFF, STATE_READ_ONLY) or not _claim_once(session_id, RUN_NOTED_SUFFIX):
        return None
    return state_label(state)


#: `probe exec` said this folder's Python has an old Probe SDK (`claim_old_sdk_line`); the folder's hash follows.
OLD_SDK_SUFFIX = ".old-sdk-"


def claim_old_sdk_line(session_id: str, folder: str) -> bool:
    """True once per chat and folder: `probe exec` may say its Python has an old Probe SDK."""
    import hashlib

    return _claim_once(session_id, OLD_SDK_SUFFIX + hashlib.sha256(os.fsencode(folder)).hexdigest()[:12])


def set_state_by_agent(session_id: str, state: str, *, is_directed: bool) -> "tuple[bool, bool]":
    """The agent's own move of this chat's switch to `state` (a stored state), decided and written under
    the chat's lock, so a `/probe` the researcher types at the same moment is never overwritten: it runs
    when the person asked (`is_directed`) or the chat is in auto (`is_auto_chat`, read inside the lock).
    `(moved, is_auto)`. The state the person asked for stays theirs when the agent sets it again with no flag. The stamp
    (`save_agent_move`) is written with the state STORED, so a move a spent
    allowance put inline still stands as the agent's (`load_agent_move`) and its next move runs too."""
    if not valid_session_id(session_id) or state not in STATES:
        return (False, False)
    with _StateLock(session_id):
        is_auto = is_auto_chat(session_id)
        if not (is_auto or is_directed):
            return (False, False)
        before = load_agent_move(session_id)
        stored = _set_session_state_locked(session_id, state, None, explicit=True)
        if stored is None:
            return (False, is_auto)
        moved = _get_move_stamp(session_id, stored)
        is_still_theirs = before is not None and before["directed"] and before["state"] == moved
        save_agent_move(session_id, moved, is_auto=is_auto, is_directed=is_directed or is_still_theirs)
    return (True, is_auto)


#: `hand_chat_to_auto`'s outcomes: handed back, already an auto chat, a computer in manual mode, nothing written,
#: and an agent's undirected call on a chat the researcher set meanwhile (refused, nothing written).
HAND_BACK_DONE = "handed"
HAND_BACK_ALREADY = "already"
HAND_BACK_MANUAL = "manual"
HAND_BACK_FAILED = "failed"
HAND_BACK_REFUSED = "refused"
#: What the person hears for each outcome (`/probe auto`, `probe session state auto`). REFUSED has none: it is
#: the agent's, answered with the agent's refusal (`switch.AGENT_MOVE_REFUSED`).
HAND_BACK_LINES = {
    HAND_BACK_DONE: "Probe: auto mode again for this chat - the agent sets Probe by the work from your next request.",
    HAND_BACK_ALREADY: "Probe: this chat is already in auto mode.",
    HAND_BACK_MANUAL: ("Probe: this computer is in manual mode, so this chat has no auto mode to return to. "
                       "`probe session control auto` turns auto mode on."),
    HAND_BACK_FAILED: "Probe: this chat could not be handed back to auto mode; nothing changed.",
}


def hand_chat_to_auto(session_id: str, *, is_agent: bool = False, is_directed: bool = False) -> str:
    """The researcher's `/probe auto`: this chat's switch is the agent's again (`is_auto_chat`), its state
    unchanged. Written under the chat's lock as the agent's auto stamp for the current state (`save_agent_move`);
    `.state-source` and the kept-out entry stay. A legacy chat (only `.tracking`/`.off`) gets `.state` first,
    which the stamp is checked against (`load_agent_move`), and loses it again when the stamp is not written:
    a failure changes nothing. From the agent's shell (`is_agent`) it runs only when the person asked
    (`is_directed`), decided again inside the lock as `set_state_by_agent` does, so a `/probe` the researcher
    typed after the agent's gate is never undone (REFUSED). A handed-back chat's first prompt counts as
    claimed (`claim_first_prompt`). One of the HAND_BACK_* outcomes."""
    if not valid_session_id(session_id):
        return HAND_BACK_FAILED
    with _StateLock(session_id):
        if not is_auto_machine():
            return HAND_BACK_MANUAL
        if is_auto_chat(session_id):
            return HAND_BACK_ALREADY
        if is_agent and not is_directed:
            return HAND_BACK_REFUSED
        current = session_state(session_id)
        if current is None:  # undecided reads as auto above; a vanished state is not handed back
            return HAND_BACK_FAILED
        try:
            has_state_file = state_path(session_id).read_text(encoding="utf-8").strip().lower() in STATES
        except OSError:
            has_state_file = False
        if not has_state_file and not _set_state_unlocked(session_id, current):
            return HAND_BACK_FAILED
        stamp = MOVED_TO_INLINE if is_inline(session_id, current) else current
        if not save_agent_move(session_id, stamp, is_auto=True):
            if not has_state_file:
                try:
                    state_path(session_id).unlink(missing_ok=True)
                except OSError:
                    pass
            return HAND_BACK_FAILED
    # The chat's first prompt is behind it: the next one gets the state's own line, not the first-prompt line.
    claim_first_prompt(session_id)
    return HAND_BACK_DONE


def _get_move_stamp(session_id: str, stored: str) -> str:
    """The agent's stamp for a move that stored `stored`: inline where a spent allowance put the daemon's `on`."""
    return MOVED_TO_INLINE if stored == STATE_FULL and is_budget_inline(session_id, STATE_DAEMON) else stored


def _remove_agent_move(session_id: str) -> None:
    try:
        get_moved_by_path(session_id).unlink()
    except OSError:
        pass


def _hand_switch_to_researcher(session_id: str) -> None:
    """The researcher set this chat's switch (`/probe`, pi's command, a terminal): it is theirs now,
    whatever it already read: the agent's stamp goes and the source is explicit. The session's
    `_StateLock` must be held (it is not reentrant)."""
    _publish_atomically(state_source_path(session_id), SOURCE_EXPLICIT + "\n")
    _remove_agent_move(session_id)


def mark_agent_move_told(session_id: str, at: "float | None" = None) -> None:
    """The person was told of the agent's move (`load_agent_move`'s `told`). Best effort. Read and rewritten under
    the chat's lock, so a newer stamp written meanwhile (a `/probe auto` hand-back, the agent's next move) is never
    replaced by the older one this caller showed. `at`: the shown move's (`load_agent_move`'s `at`); a newer move
    stamped since stays untold, so the person still hears of it. None marks whatever stamp is there."""
    with _StateLock(session_id):
        try:
            stamp = json.loads(get_moved_by_path(session_id).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(stamp, dict) and (at is None or _finite(stamp.get("at")) == at):
            stamp["told"] = True
            _publish_atomically(get_moved_by_path(session_id), json.dumps(stamp) + "\n")


def get_kept_out_dir(root: "Path | None" = None) -> Path:
    """Where the kept-out chats are listed: beside `sessions/` in `root` (a sessions folder's
    parent; this process's Probe state folder when None)."""
    return (state_dir() if root is None else root) / KEPT_OUT_DIRNAME


def _save_kept_out(session_id: str, state: str) -> None:
    """An explicit move: read or off keeps the chat out, anything else lets it in. Best effort."""
    path = get_kept_out_dir() / session_id
    if state in (STATE_READ_ONLY, STATE_OFF):
        _publish_atomically(path, state + "\n")
        return
    try:
        path.unlink()
    except OSError:
        pass


def is_kept_out(session_id: str, sessions: "Path | None" = None) -> bool:
    """Was this chat switched to read or off on purpose? Listed kept out, or its own `.state`
    reads read-only or off from an explicit move (an older client's records no source: explicit).
    A default it started at (new chats off) keeps nothing out. `sessions`: a registrant's
    sessions folder (this process's when None); the list is beside it."""
    if not valid_session_id(session_id):
        return False
    folder = sessions_dir() if sessions is None else sessions
    if (get_kept_out_dir(folder.parent) / session_id).is_file():
        return True
    try:
        state = (folder / (session_id + ".state")).read_text(encoding="utf-8").strip().lower()
    except OSError:
        return False
    return state in (STATE_READ_ONLY, STATE_OFF) and state_source(session_id, folder) != SOURCE_DEFAULT


def load_kept_out_chats(root: "Path | None" = None) -> "set[str]":
    """Every chat kept out on this computer (`get_kept_out_dir`); empty when none or unreadable."""
    try:
        names = os.listdir(get_kept_out_dir(root))
    except OSError:
        return set()
    return {name for name in names if valid_session_id(name)}



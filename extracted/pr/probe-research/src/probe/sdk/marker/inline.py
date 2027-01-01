# ---------------------------------------------------------------------------
# INLINE: the researcher hands Probe to the agent (Richard 2026-10-06)
# ---------------------------------------------------------------------------
#
# `/probe inline`, typed by the researcher in a daemon-profile session, turns
# the daemon off and lets the agent read and write Probe itself, recording by
# track-work as written. Reachable from any state; any other switch move ends
# it. The researcher moves it: a typed prompt, pi's `/probe` command or
# `probe session state inline` from a terminal. The agent moves it with that same
# command, in an auto chat or with `--manual`; the guard refuses it otherwise and
# ignores `inline` in a Skill call. The one automatic exception is a trusted daemon
# model response with HTTP 429/code budget_exhausted (`inline_on_budget`): full
# daemon becomes full inline, while read-only daemon stays read-only inline.
# Replaces the agent-initiated takeover of 10-05.
# In the agent profile `inline` is `on`: the agent already records there.
#
# STORED AS `full` PLUS A MARKER. Every gate already reads `full` as "the agent
# records", and an older copy of this module meeting an unknown state byte would
# read it as recording anyway, so no new byte. The marker `<sid>.inline` is what
# makes a `full` inline: a `full` without one (an older CLI's `track`) is NOT
# inline and opens nothing.
# The researcher's `/probe inline` (`switch_to_inline`) always stores `full`,
# from any state: typed in a read-only session it hands the agent writes too, by
# design (the researcher chose it). Only the budget handoff (`inline_on_budget`)
# keeps a read-only session read-only: it stores `read-only` with `mode` in the
# marker, so every write gate keeps refusing writes there.
#
#     <sid>.inline      {"from": "daemon" | "read-only" | "off", "since": <epoch s>}
#                       (+ "mode": "full" | "read-only", "reason": "budget_exhausted"
#                          for a confirmed quota handoff)
#                       (+ "reason": "agent" when an auto chat's agent took it by itself, "daemon_down" when it
#                          did over a Probe daemon that was down: `daemon/way_back.py` gives the chat back; and
#                          "refused_key": the short hash of the daemon's key when a refusal is why, never the key)
#                       (+ "until" once closed but not yet logged: see below)
#     <sid>.inline-log  one {"since", "until", "from"} (+ "reason") line per interval that ended
#
# The daemon skips the events stamped inside those intervals (`inline_intervals`):
# the switch's own times, not the moment a worker noticed.
#
# ORDER, so a reader that takes no lock never sees an inline state that is not
# one: entry writes the marker, then the state; leaving logs the interval, then
# writes the state, then removes the marker. A leave whose log cannot be written
# keeps the marker, closed (`until`), so the stretch is never handed back to the
# daemon. Writers take `_StateLock`.

INLINE_WORD = "inline"
INLINE_SUFFIX = ".inline"
INLINE_LOG_SUFFIX = ".inline-log"
INLINE_SHOWN_SUFFIX = ".inline-shown"
#: The states `/probe inline` is typed from (any; `off` also for no state yet).
INLINE_FROM = (STATE_DAEMON, STATE_READ_ONLY, STATE_OFF)
#: The marker `reason` of a stretch a spent daemon allowance opened (`inline_on_budget`, `_publish_budget_marker`).
BUDGET_INLINE_REASON = "budget_exhausted"
#: The marker `reason` of a stretch a headless chat opened at its start (`seed_started`, Q3 audit 12-13): its
#: harness says no person is present, so nobody could type `/probe inline`.
HEADLESS_INLINE_REASON = "headless"
#: The marker `reason` of a stretch an auto chat's agent opened itself because its Probe daemon was down
#: (`switch_to_inline`). It ends by itself (`end_agents_inline`), as the next one does.
DAEMON_DOWN_INLINE_REASON = "daemon_down"
#: The marker `reason` of any other stretch an auto chat's agent opened by itself: for one command the task required.
#: A client that does not know it reads no reason, so the chat stays inline.
AGENT_INLINE_REASON = "agent"
INLINE_REASONS = (BUDGET_INLINE_REASON, HEADLESS_INLINE_REASON, DAEMON_DOWN_INLINE_REASON, AGENT_INLINE_REASON)
INLINE_DISPLAY = INLINE_STATE_DISPLAY[STATE_FULL]
#: The skills an inline agent records by (the main agent's versions), shipped as
#: plain files in the lean plugin's `inline/` folder (`make sync-daemon-plugin`;
#: never under `skills/`, which would list them); pi names its own package's.
INLINE_SKILL_FILES = ("track-work/SKILL.md", "write-summary/SKILL.md", "edit-notes/SKILL.md")
#: What the agent is told when the researcher switches to inline, and again after
#: a compaction or resume (Richard's approved text, 2026-10-06). Short on purpose:
#: Claude Code saves hook context over ~2 KB to a file, so the skills go by path.
#: `{reads}` is its last sentence, by what this machine's `probe` CLI can do
#: (`inline_notice`).
INLINE_NOTICE = (
    "Probe is `on (inline)` for this conversation: the Probe daemon is off, and you read and "
    "write Probe yourself with the `probe` CLI, recording the work as it happens. Before "
    "recording, read the three skills you record by: {track_work}, {write_summary} and {edit_notes}. "
    "{reads}"
)
#: How an inline agent reads where the CLI has the read bridge (`probe mcp tools|call`,
#: CLI 0.220.0: the hooks' `version_check.INLINE_BRIDGE_MIN_CLI`).
INLINE_READS = (
    "This session has no Probe MCP tools: where a skill names one, run `probe mcp tools` to see "
    "them and `probe mcp call <tool> '<json args>'` to use one."
)
#: ...and where the CLI is older, or its version unknown: the plugin and the CLI
#: update on their own schedules, and naming commands the CLI lacks sends the
#: agent to `No such command`.
INLINE_READS_OLD_CLI = (
    "This session has no Probe MCP tools, and this machine's `probe` CLI is too old to read Probe "
    f"here: update it (`{AGENT_COMMAND} update --json`)."
)


def inline_path(session_id: str) -> Path:
    return state_path(session_id).with_suffix(INLINE_SUFFIX)


def inline_log_path(session_id: str) -> Path:
    return state_path(session_id).with_suffix(INLINE_LOG_SUFFIX)


def _state_lock_path(session_id: str) -> Path:
    return state_path(session_id).with_suffix(".lock")


class _StateLock:
    """One per-session lock around every state move: a switch re-reads the
    state inside it, so two moves landing the same instant apply one after the
    other. It waits: a move made unlocked after a timeout could be overwritten
    by the very move it waited for. Any process of the same user can still
    write the files directly; this orders Probe's own writers. No flock
    provider (`_fcntl`) or no lock file: unlocked, as every move was before."""

    def __init__(self, session_id: str, path: "Path | None" = None) -> None:
        self.session_id = session_id
        #: Another file to lock instead (one small record of the session's own).
        self.path = path
        self.fd: "int | None" = None

    def __enter__(self) -> "_StateLock":
        module = _fcntl()
        if module is None:
            return self
        try:
            path = self.path or _state_lock_path(self.session_id)
            path.parent.mkdir(parents=True, exist_ok=True)
            self.fd = os.open(str(path), os.O_CREAT | os.O_RDWR, 0o600)
            module.flock(self.fd, module.LOCK_EX)
        except OSError:
            self._close()
        return self

    def __exit__(self, *exc: object) -> None:
        self._close()

    def _close(self) -> None:
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None


def _finite(value: object) -> "float | None":
    """A finite number, or None: a marker or log line is read as data, and an
    `Infinity` there would hand every event of the session to nobody."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def inline_marker(session_id: str) -> "dict | None":
    """The marker (`{"from", "since"}`, plus `"until"` when closed but not yet
    logged), or None. A malformed or unreadable one is None."""
    try:
        return _load_inline_marker(session_id)
    except OSError:
        return None


def _load_inline_marker(session_id: str) -> "dict | None":
    """`inline_marker`, raising OSError when a marker is there and cannot be read."""
    if not valid_session_id(session_id):
        return None
    try:
        data = json.loads(inline_path(session_id).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("from") not in INLINE_FROM:
        return None
    since = _finite(data.get("since"))
    if since is None:
        return None
    marker: dict = {"from": data["from"], "since": since}
    if "mode" in data:
        if data["mode"] not in (STATE_FULL, STATE_READ_ONLY):
            return None
        marker["mode"] = data["mode"]
    if data.get("reason") in INLINE_REASONS:
        marker["reason"] = data["reason"]
    if isinstance(data.get("refused_key"), str):
        marker["refused_key"] = data["refused_key"]
    if "until" in data:
        until = _finite(data.get("until"))
        if until is None or until < since:
            return None
        marker["until"] = until
    return marker


def _open_marker(session_id: str, state: "str | None" = None) -> "dict | None":
    """The marker of the stretch the session is in now, or None: the state is
    the marker's mode (`full` by default), the session is the daemon's or no plugin
    marked it (`seed_inline`'s chat), and the marker is open (no `until`). One read of
    each file; the guard asks before every call. One nobody can read is None."""
    try:
        return _load_open_marker(session_id, state)
    except OSError:
        return None


def _load_open_marker(session_id: str, state: "str | None" = None) -> "dict | None":
    """`_open_marker`, raising OSError when a marker is there and cannot be read: a caller that moves the switch or
    rewrites the marker must not take that for none."""
    if state is None:
        state = session_state(session_id)
    if state not in (STATE_FULL, STATE_READ_ONLY) or session_profile(session_id) not in (RECORDER_DAEMON, None):
        return None
    marker = _load_inline_marker(session_id)
    return marker if marker is not None and "until" not in marker and marker.get("mode", STATE_FULL) == state else None


def is_inline(session_id: str, state: "str | None" = None) -> bool:
    """Is manual or trusted confirmed-quota inline active? See `_open_marker`."""
    return _open_marker(session_id, state) is not None


def switch_to_inline(session_id: str, now: "float | None" = None, *, is_agent: bool = False,
                     is_directed: bool = False) -> bool:
    """`/probe inline`: the researcher's (a typed prompt, pi's command or a terminal), or with
    `is_agent` the agent's own (`session state inline`: when the person asked, `is_directed`, or the
    chat is in auto, read inside the lock). True when the session is inline (in the agent profile:
    `on`) afterwards. In a daemon-profile session: the marker (`from` the state before, `off` when
    there was none), then `full`; a session already inline stays, though the researcher's move still
    makes the switch theirs (`_hand_switch_to_researcher`). A stretch closed earlier whose log could not be
    written is logged first, or nothing moves: overwriting its marker would hand that stretch back to
    the daemon. The agent's own move says so in the marker (`_load_agents_reason`), so it ends by itself; a
    person's inline never does, or takes it back (`_keep_inline`)."""
    if not valid_session_id(session_id):
        return False
    if session_profile(session_id) != RECORDER_DAEMON:
        if is_agent:
            return set_state_by_agent(session_id, STATE_FULL, is_directed=is_directed)[0]
        return set_session_state(session_id, STATE_FULL, now)
    with _StateLock(session_id):
        is_auto = is_auto_chat(session_id)
        if is_agent and not (is_auto or is_directed):
            return False
        is_own = is_agent and is_auto and not is_directed
        moved = _enter_inline_locked(session_id, now, _load_agents_reason(session_id) if is_own else None)
        if moved and not is_own and not _keep_inline(session_id):
            return False
        if moved and is_agent:
            save_agent_move(session_id, MOVED_TO_INLINE, is_auto=is_auto, is_directed=is_directed)
        elif moved:
            _hand_switch_to_researcher(session_id)
    return moved


def _log_closed_stretch(session_id: str) -> bool:
    """Log the stretch a marker was kept for (its log had failed, or the switch left it unread: `_get_left_at`), before a
    new one overwrites it. False: that failed again, or the marker cannot be read, so it must stay: overwriting it would
    hand its stretch back to the daemon."""
    try:
        marker = _load_inline_marker(session_id)
    except OSError:
        return False
    if marker is None:
        return True
    is_left = "until" not in marker and session_state(session_id) != marker.get("mode", STATE_FULL)
    ended = _get_left_at(session_id, marker) if is_left else marker.get("until")
    return ended is None or _log_inline_interval(session_id, marker, ended)


def _enter_inline_locked(session_id: str, now: "float | None", agents_reason: "dict | None" = None,
                         left: "str | None" = None) -> bool:
    """`switch_to_inline`'s move, with the session's `_StateLock` already held. `agents_reason`: `_load_agents_reason`'s
    answer, for the new marker. `left`: the mode a stretch cut short began in (`heal_closed_full`)."""
    state = session_state(session_id)
    if is_inline(session_id, state) and state == STATE_FULL:
        return True
    stale = inline_marker(session_id)
    if stale is not None and "until" not in stale and is_inline(session_id, state):
        if _close_inline(session_id, stale, now) is not False:
            return False
    if not _log_closed_stretch(session_id):
        return False
    at = time.time() if now is None else now
    prior = left or (state if state in INLINE_FROM else STATE_OFF)
    marker = {"from": prior, "since": at, **(agents_reason or {})}
    if not _publish_atomically(inline_path(session_id), json.dumps(marker) + "\n"):
        return False
    if not _set_state_unlocked(session_id, STATE_FULL, at):
        _remove_inline_marker(session_id)
        return False
    _save_kept_out(session_id, STATE_FULL)
    return True


def seed_inline(session_id: str, default: "str | None" = None, now: "float | None" = None) -> bool:
    """Seed the switch of a chat Probe's hooks never started (open before the install,
    or its hooks never ran) from `default` (the new-chat default when None). True when
    THIS call decided; a decision on disk is never touched.

    Its `on` is `on (inline)` (Richard 2026-11-06): no session-start hook attached a
    daemon worker or told its agent the daemon records, and neither Claude Code nor
    Codex loads a plugin into a chat already open. Stored as the marker, then `full`,
    and NO profile mark: nothing refuses the agent's own `probe` calls, `probe mcp` is
    its read path, and the stretch is logged if the chat ever moves to the daemon.
    `read-only` and `off` are themselves."""
    if not valid_session_id(session_id):
        return False
    if default is None:
        default, where = resolve_state_default(None)
        source = seed_source(where)
    else:
        source = SOURCE_DEFAULT
    if default not in (STATE_FULL, STATE_DAEMON):
        return set_session_state_if_absent(session_id, default, source=source)
    with _StateLock(session_id):
        if session_state(session_id) is not None:
            return False
        if session_profile(session_id) is not None:
            # A plugin did start it and its seed is still landing: the value that seed writes.
            return _seed_started_locked(session_id, seed_state(session_id, default), source)
        if not _log_closed_stretch(session_id):
            return False
        at = time.time() if now is None else now
        if not _publish_atomically(inline_path(session_id), json.dumps({"from": STATE_OFF, "since": at}) + "\n"):
            return set_session_state_if_absent(session_id, STATE_FULL, source=source)
        if set_session_state_if_absent(session_id, STATE_FULL, source=source):
            return True
        _remove_inline_marker(session_id)
        return False


def repair_switch(session_id: "str | None") -> bool:
    """Give a chat's stored switch the files today's client writes, then heal it (`heal_closed_full`): a missing
    `.state-source` becomes `explicit` (anthrogen T15), what `state_source` already reads for it. True when it
    wrote; never raises. The CLI, the guard hook and the session-start hook run it before they judge anything,
    so no person runs anything."""
    try:
        if not valid_session_id(session_id) or session_state(session_id) is None:
            return False
        is_claimed = False
        if not state_source_path(session_id).exists():
            with _StateLock(session_id):  # a switch forgotten meanwhile is undecided: its next seed claims `default`
                is_claimed = session_state(session_id) is not None and _claim_source(session_id, SOURCE_EXPLICIT)
        return heal_closed_full(session_id) is not None or is_claimed
    except Exception:  # noqa: BLE001 -- a repair never costs the command or the hook
        return False


# ---------------------------------------------------------------------------
# A CLOSED `full`, HEALED (D15, report 2d636b4c, 2026-12-17)
# ---------------------------------------------------------------------------
#
# A daemon-profile `full` with no open inline stretch is neither the daemon's nor the agent's: an agent-profile
# `full` (or an older client's) whose chat resumed under the lean plugin (`.profile` marked, `.state` kept), or a
# `.state` a prune kept without its `.inline`. `probe ask` refused it while the service called it inline. It is
# healed here, never refused: the researcher's last move decides. Every leave stamps its stretch's end BEFORE it
# writes `.state`, so only a manual stretch whose closed marker ended AFTER `.state` was written is a last move to
# reopen; anything else (no stretch, a budget or headless one, a leave, an interrupted entry) was an `on`, which
# this profile stores as `daemon` (or, while the allowance is spent, as an `on` stores it then). Who set the
# switch is kept.


#: How far a file's mtime may trail the `time.time()` stamped just before it was written (the kernel's coarse clock).
_MTIME_TICK_S = 0.05


def _is_closed_full(session_id: str, state: "str | None") -> bool:
    """OSError while its marker cannot be read: it may well be inline, so nothing is healed."""
    return (state == STATE_FULL and session_profile(session_id) == RECORDER_DAEMON
            and _load_open_marker(session_id, state) is None)


def _was_last_move_inline(session_id: str) -> bool:
    """Did a stretch somebody switched to (a person, or the agent: `_ENDING_REASONS`) end, by its closed
    marker, after `.state` was last written, and not in the future?"""
    marker = _load_inline_marker(session_id)
    if marker is None or "until" not in marker or marker.get("mode", STATE_FULL) != STATE_FULL:
        return False
    if marker.get("reason", AGENT_INLINE_REASON) not in _ENDING_REASONS:
        return False
    try:
        written = state_path(session_id).stat().st_mtime
    except OSError:
        return False  # only a legacy `.tracking = on`: an `on`
    # A tick past `.state`: a file's mtime comes from a coarser clock than the `until` a leave stamped just before.
    return written + _MTIME_TICK_S < marker["until"] <= time.time() + _SOURCE_SLACK_S


def _load_auto_move(session_id: str) -> "str | None":
    """The target of the agent's auto move this `full` still carries (`load_agent_move` reads none for a closed
    stretch), or None."""
    try:
        stamp = json.loads(get_moved_by_path(session_id).read_text(encoding="utf-8"))
        moved = state_path(session_id).stat().st_mtime
    except (OSError, ValueError):
        return None
    at = _finite(stamp.get("at")) if isinstance(stamp, dict) else None
    if at is None or stamp.get("by") != MOVED_BY_AGENT or stamp.get("auto") is not True or moved > at + _SOURCE_SLACK_S:
        return None
    target = stamp.get("state")
    return target if target in (STATE_FULL, MOVED_TO_INLINE) else None  # only a move that left this `full`


def heal_closed_full(session_id: str) -> "str | None":
    """Heal a closed `full` (the block above): the state stored, or None when nothing moved. Never raises."""
    try:
        if not valid_session_id(session_id) or not _is_closed_full(session_id, session_state(session_id)):
            return None
        with _StateLock(session_id):
            if not _is_closed_full(session_id, session_state(session_id)):
                return None
            auto_move = _load_auto_move(session_id)
            was_default = state_source(session_id) == SOURCE_DEFAULT
            if _was_last_move_inline(session_id):
                marker = _load_inline_marker(session_id) or {}
                reason = {key: marker[key] for key in _ENDING_KEYS if key in marker}
                healed = STATE_FULL if _enter_inline_locked(session_id, None, reason, marker.get("from")) else None
            else:
                healed = _set_session_state_locked(session_id, STATE_DAEMON, None, explicit=False)
            if healed is None:
                return None
            if was_default:  # after the state, as the seed's source, so the heal reads as no one's move
                _publish_atomically(state_source_path(session_id), SOURCE_DEFAULT + "\n")
            if auto_move is not None:  # the agent's auto move stays its own
                save_agent_move(session_id, MOVED_TO_INLINE if is_inline(session_id) else healed, is_auto=True)
            return healed
    except Exception:  # noqa: BLE001 -- a heal never costs the read
        return None


def load_healed_state(session_id: str) -> "str | None":
    """THE reader of a chat's mode (D15): its stored state once a closed `full` is healed. `probe ask`, the CLI and
    the guard and session-start hooks (through `repair_switch`) read it; the tap reads the healed file at its
    next beat, so none refuses what another serves."""
    heal_closed_full(session_id)
    return session_state(session_id)


def inline_on_budget(session_id: str, expected_state: str, now: "float | None" = None) -> bool:
    """Trusted daemon handoff after a structured monthly-quota refusal.

    Never a CLI/agent switch door. The worker classifies the refusal first;
    this atomic compare-and-set preserves a concurrent explicit read/off move,
    the configured recorder and machine defaults. Read-only stays read-only.
    """
    if not valid_session_id(session_id) or expected_state not in (STATE_DAEMON, STATE_READ_ONLY):
        return False
    with _StateLock(session_id):
        if session_profile(session_id) != RECORDER_DAEMON or session_state(session_id) != expected_state:
            return False
        if is_inline(session_id, expected_state):
            return True
        if not _log_closed_stretch(session_id):
            return False
        target = STATE_FULL if expected_state == STATE_DAEMON else STATE_READ_ONLY
        # The handoff is the daemon's, never the person's: an auto chat stays the agent's (`is_auto_chat`).
        was_default = state_source(session_id) == SOURCE_DEFAULT
        move = load_agent_move(session_id)
        if not _publish_budget_marker(session_id, expected_state, target, now):
            return False
        if was_default:  # claimed before the state, as the seed claims it, so no reader sees the move as the person's
            _publish_atomically(state_source_path(session_id), SOURCE_DEFAULT + "\n")
        if not _set_state_unlocked(session_id, target):
            _remove_inline_marker(session_id)
            return False
        if not was_default and move is not None and move["auto"]:
            # The agent's `read` stays its `read`; its daemon `on` is now its chat, inline.
            save_agent_move(session_id, move["state"] if target == expected_state else MOVED_TO_INLINE, is_auto=True,
                            is_directed=move["directed"])
        return True


def seed_started(session_id: str, default: str, where: str, agent: "str | None" = None,
                 headless: "dict | None" = None) -> bool:
    """Seed a chat Probe's hooks started (the session-start hook, `probe session initialize`): its state from
    `default` by who records (`seed_state`), its source by where that default came from (`seed_source(where)`).
    While the team's daemon allowance is spent a daemon seed starts inline (`get_budget_inline_state`), marker
    first. A chat no person attends (`headless`, `find_headless_start`) opens inline by itself, or takes the
    switch of the chat it was started from (`_seed_headless_locked`). True when this call seeded it."""
    state = seed_state(session_id, default, agent)
    source = seed_source(where)
    if headless is not None:
        with _StateLock(session_id):
            return _seed_headless_locked(session_id, state, source, headless)
    if get_budget_inline_state(session_id, state) is None:
        return set_session_state_if_absent(session_id, state, source=source)
    with _StateLock(session_id):
        return _seed_started_locked(session_id, state, source)


def _seed_started_locked(session_id: str, state: str, source: "str | None") -> bool:
    """`seed_started`'s seed of `state` (already resolved by `seed_state`), the chat's `_StateLock` held: inline
    with the budget marker while the allowance is spent, else as asked."""
    budget = get_budget_inline_state(session_id, state)
    if budget is None:
        return set_session_state_if_absent(session_id, state, source=source)
    if session_state(session_id) is not None:
        return False
    if not _log_closed_stretch(session_id):
        return False
    if not _publish_budget_marker(session_id, state, budget, None):
        return set_session_state_if_absent(session_id, state, source=source)
    if set_session_state_if_absent(session_id, budget, source=source):
        return True
    _remove_inline_marker(session_id)
    return False


def _seed_headless_locked(session_id: str, state: str, source: "str | None", headless: dict) -> bool:
    """`seed_started` for a chat no person attends (Q3, audit 12-13), the chat's `_StateLock` held.

    Started from inside another chat (`nested`): its switch, as `_seed_child_locked` takes it, when Probe reads
    the parent's; else seeded as any chat, never opened by itself. Else, in the daemon profile, a seed that
    records or reads opens inline at that level, as `/probe inline` would: nobody is there to type it. The agent
    profile's own `full` already records."""
    if session_state(session_id) is not None:
        return False
    parent = headless.get("parent")
    parent_state = session_state(parent) if parent else None
    if parent_state is not None:
        return _seed_child_locked(session_id, state, source, parent, parent_state)
    if parent or headless.get("nested"):
        return _seed_started_locked(session_id, state, source)
    if session_profile(session_id) != RECORDER_DAEMON or state not in (STATE_DAEMON, STATE_FULL, STATE_READ_ONLY):
        return _seed_started_locked(session_id, state, source)
    return _open_headless_locked(session_id, state, STATE_READ_ONLY if state == STATE_READ_ONLY else STATE_FULL,
                                 source)


def _seed_child_locked(session_id: str, state: str, source: "str | None", parent: str, parent_state: str) -> bool:
    """A headless chat started from inside `parent` (R5, audit 12-13): the parent's stored state and its open
    inline stretch, or the child's own state when its launch named one that records less (`PROBE_SESSION_STATE`
    `off`, or `read-only` under a parent that isn't off): a daemon or quota handoff never takes it past the parent.
    Never more writing than the parent has, decided before anything is published, and the agent moves the
    child's switch only where the parent's agent may move the parent's: a closed chat can't write through a child."""
    parent_access = get_agent_access(parent, parent_state)
    if source == SOURCE_EXPLICIT and (state == STATE_OFF or (state == STATE_READ_ONLY and parent_state != STATE_OFF)):
        seed, mode = state, None  # the child's own launch records less: kept (more is never the child's to take)
    else:
        seed = parent_state
        mode = parent_state if parent_access.is_recording and parent_state in (STATE_FULL, STATE_READ_ONLY) else None
    if not parent_access.can_move_switch:
        source = SOURCE_EXPLICIT  # the parent's agent may not move its switch, so the child's may not either
    if mode is not None:
        return _open_headless_locked(session_id, parent_state, mode, source)
    if get_agent_access(session_id, seed).can_write and not parent_access.can_write:
        seed = STATE_READ_ONLY  # this chat's profile would write where the parent can't
    return set_session_state_if_absent(session_id, seed, source=source)


def _open_headless_locked(session_id: str, from_state: str, mode: str, source: "str | None") -> bool:
    """Seed `mode` (`full` or `read-only`) as an open inline stretch from `from_state`, reason headless: the marker
    first, as every inline move. Outside the daemon profile the state alone (no marker: nothing reserves it)."""
    if session_profile(session_id) != RECORDER_DAEMON:
        return set_session_state_if_absent(session_id, mode, source=source)
    if not _log_closed_stretch(session_id):
        return False
    marker = {"from": from_state if from_state in INLINE_FROM else STATE_OFF, "since": time.time(), "mode": mode,
              "reason": HEADLESS_INLINE_REASON}
    if not _publish_atomically(inline_path(session_id), json.dumps(marker) + "\n"):
        return set_session_state_if_absent(session_id, from_state, source=source)
    if set_session_state_if_absent(session_id, mode, source=source):
        return True
    _remove_inline_marker(session_id)
    return False


def _publish_budget_marker(session_id: str, from_state: str, mode: str, now: "float | None") -> bool:
    """The marker of a stretch the spent allowance opened: `from` the daemon state it replaces, `mode` stored."""
    at = time.time() if now is None else now
    marker = {"from": from_state, "since": at, "mode": mode, "reason": BUDGET_INLINE_REASON}
    return _publish_atomically(inline_path(session_id), json.dumps(marker) + "\n")


# ---------------------------------------------------------------------------
# A SPENT ALLOWANCE, remembered (Richard 2026-11-08)
# ---------------------------------------------------------------------------
# The free team's month refusal (`scope: team_month`, read by the worker's `_quota_inline`) is remembered on the
# machine for an hour, so every daemon move and seed of a daemon-profile chat lands inline at once
# (`get_budget_inline_state`) instead of rediscovering it with a refused call. It only lapses: an answer may come
# from a call admitted before the cap. Keyed by who is signed in (`_get_sign_in_key`: the context, its server and
# a hash of its token), so a refusal another team or another sign-in got steers nothing.
#
#     daemon-budget.json   {"sign_in": <key>, "at": <epoch s>, "until": <epoch s>}

DAEMON_BUDGET_FILENAME = "daemon-budget.json"
#: How long a spent month stays remembered; after it the next daemon move tries the daemon once.
DAEMON_BUDGET_LAPSE_S = 3600.0
#: The refusal scope that is the team's month (`TEAM_MONTH_SCOPE` in app/agents/companion/router.py).
TEAM_MONTH_SCOPE = "team_month"


def get_daemon_budget_path() -> Path:
    return state_dir() / DAEMON_BUDGET_FILENAME


def _get_sign_in_key() -> str:
    """Who is signed in, as the record keys it: the current context's name, server and a hash of its daemon
    credential (the machine key or `companion_token`, the one a refusal answered; else its token). A new sign-in under the same
    name, or another team, is another key. Read from the config on every side, never the token itself."""
    data = _read_config()
    name = str(data.get("current_context") or "default")
    context = get_active_context(data) if isinstance(data.get("contexts"), dict) else {}
    token = load_daemon_key(context) or str(context.get("token") or "")
    digest = _hash_key(token)
    return f"{name}|{context.get('base_url') or ''}|{digest}"


def save_daemon_budget_spent(now: "float | None" = None, *, upgrade_url: "str | None" = None) -> bool:
    """Remember the team's month refusal for `DAEMON_BUDGET_LAPSE_S`. True when written."""
    at = time.time() if now is None else now
    record = {"sign_in": _get_sign_in_key(), "at": at, "until": at + DAEMON_BUDGET_LAPSE_S}
    if upgrade_url:
        record["upgrade_url"] = upgrade_url
    try:
        state_dir().mkdir(parents=True, exist_ok=True)
    except OSError:
        return False
    return _publish_atomically(get_daemon_budget_path(), json.dumps(record) + "\n")


def _read_daemon_budget(now: "float | None" = None) -> "dict | None":
    """Only a live refusal for the current sign-in, even if a stored expiry is too far away."""
    try:
        data = json.loads(get_daemon_budget_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    at, until = _finite(data.get("at")), _finite(data.get("until"))
    moment = time.time() if now is None else now
    if (at is not None and until is not None and at <= moment < min(until, at + DAEMON_BUDGET_LAPSE_S)
            and data.get("sign_in") == _get_sign_in_key()):
        return data
    return None


def is_daemon_budget_spent(now: "float | None" = None) -> bool:
    return _read_daemon_budget(now) is not None


def get_daemon_budget_upgrade_url() -> "str | None":
    """A printable dashboard URL supplied with the current team's allowance refusal."""
    from urllib.parse import urlsplit

    url = (_read_daemon_budget() or {}).get("upgrade_url")
    if not isinstance(url, str) or not url.isprintable() or any(c.isspace() for c in url):
        return None
    try:
        parts = urlsplit(url)
        if parts.scheme in {"http", "https"} and parts.hostname and parts.username is None and parts.password is None:
            return url
    except ValueError:
        pass
    return None


def get_budget_inline_state(session_id: str, state: str) -> "str | None":
    """What a move or seed to `state` stores instead while the allowance is spent: `full` for the daemon's
    `on`, `read-only` (inline) for its read, in a daemon-profile chat (`inline_on_budget`'s rule). None: as asked."""
    if state not in (STATE_DAEMON, STATE_READ_ONLY) or session_profile(session_id) != RECORDER_DAEMON:
        return None
    if not is_daemon_budget_spent():
        return None
    return STATE_FULL if state == STATE_DAEMON else STATE_READ_ONLY


def is_budget_inline(session_id: str, state: str) -> bool:
    """Is the chat now inline where a spent allowance put `state` (`get_budget_inline_state`)? The read-back a
    caller checks a move by."""
    marker = inline_marker(session_id)
    return (marker is not None and marker.get("reason") == BUDGET_INLINE_REASON and "until" not in marker
            and marker.get("from") == state and session_state(session_id) == marker.get("mode"))


def _log_replaced_stretch(session_id: str, marker: "dict | None", now: "float | None") -> bool:
    """Before a budget stretch replaces `marker`: log the stretch it holds. True when there was nothing to log or
    its line landed; on False nothing on disk changed (unlike `_close_inline`), so the move can refuse cleanly."""
    if marker is None:
        return True
    if "until" not in marker and session_state(session_id) != marker.get("mode", STATE_FULL):
        left_at = _get_left_at(session_id, marker)
        return left_at is None or _log_inline_interval(session_id, marker, left_at)
    return _log_inline_interval(session_id, marker, marker.get("until", now))


def _get_left_at(session_id: str, marker: dict) -> "float | None":
    """For an open `marker` beside another state: when the switch left its stretch, a move that could not read the
    marker (`_set_session_state_locked`). None for an entry that crashed before its switch moved: that claims
    nothing."""
    try:
        moved = state_path(session_id).stat().st_mtime
    except OSError:
        return None
    return moved if moved > marker["since"] else None


def _load_inline_text(session_id: str) -> "str | None":
    """The marker file as written, to put back when a move that replaced it fails; None when there is none."""
    try:
        return inline_path(session_id).read_text(encoding="utf-8")
    except OSError:
        return None


def _restore_inline_text(session_id: str, text: "str | None") -> None:
    """Put back the marker `_load_inline_text` read (remove it when there was none)."""
    if text is None:
        _remove_inline_marker(session_id)
    else:
        _publish_atomically(inline_path(session_id), text)


def _close_inline(session_id: str, marker: "dict | None", now: "float | None") -> "bool | None":
    """Before a switch moves away: log the stretch the session is in, or retry
    one closed earlier. True when the marker must STAY (its interval could not be
    logged: an open one is rewritten closed, so the daemon still skips the
    stretch), False when it can go, None when neither the log nor the closed
    marker could be written (the move must not happen).

    Open means open whatever the profile says now: pi rewrites `<sid>.profile` on
    every start, and a stretch must not lose its log to that."""
    if marker is None:
        return False
    if "until" in marker:
        return not _log_inline_interval(session_id, marker, marker["until"])
    until = time.time() if now is None else now
    if session_state(session_id) != marker.get("mode", STATE_FULL):
        until = _get_left_at(session_id, marker)
        if until is None:
            return False
    if _log_inline_interval(session_id, marker, until):
        return False
    closed = {**marker, "until": until}
    return True if _publish_atomically(inline_path(session_id), json.dumps(closed) + "\n") else None


def _log_inline_interval(session_id: str, marker: dict, now: "float | None") -> bool:
    """Append `{"since", "until", "from"}` (and the marker's `reason`) to the interval log. True when the
    whole line landed."""
    until = time.time() if now is None else now
    # A leading newline too: a row torn by an earlier short write stays on a line
    # of its own (unreadable, skipped) instead of swallowing this one.
    row = {"since": marker["since"], "until": until, "from": marker["from"]}
    if "reason" in marker:
        row["reason"] = marker["reason"]
    data = ("\n" + json.dumps(row) + "\n").encode("utf-8")
    try:
        fd = os.open(str(inline_log_path(session_id)), os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
        try:
            return os.write(fd, data) == len(data)
        finally:
            os.close(fd)
    except OSError:
        return False


def _remove_inline_marker(session_id: str) -> None:
    try:
        inline_path(session_id).unlink()
    except OSError:
        pass


def _load_inline_log(session_id: str) -> "list[dict]":
    """Each well-formed row of the interval log, oldest first. One that is there and cannot be read raises OSError:
    nobody knows then whether the chat was inline."""
    try:
        lines = inline_log_path(session_id).read_text(encoding="utf-8", errors="replace").splitlines()
    except FileNotFoundError:
        return []
    rows = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        since = _finite(row.get("since")) if isinstance(row, dict) else None
        until = _finite(row.get("until")) if isinstance(row, dict) else None
        if since is not None and until is not None and since <= until:
            rows.append({**row, "since": since, "until": until})
    return rows


def inline_intervals(session_id: str) -> "list[tuple[float, float | None]]":
    """Every manual or trusted confirmed-quota inline stretch in this session,
    `(since, until)` in epoch seconds, the open one first with `until` None. The
    daemon leaves the events stamped inside them to the agent.

    The OPEN one is read FIRST: leaving logs the interval before it moves the
    state, so whichever side of a move this read lands on, the stretch is in one
    of the two answers. A marker kept closed (its log failed) or left unread (`_get_left_at`) counts too. OSError
    when the marker or the log is there and cannot be read: unknown, never "none"."""
    out: "list[tuple[float, float | None]]" = []
    if not valid_session_id(session_id):
        return out
    marker = _load_inline_marker(session_id)
    if marker is not None and "until" not in marker:
        if _load_open_marker(session_id) is not None:
            out.append((marker["since"], None))
        else:
            # Not inline (any more): a leave whose log failed closes the marker
            # before it moves the state, so read it again; a logged leave is in
            # the log, read below.
            marker = _load_inline_marker(session_id)
            if marker is not None:
                until = marker["until"] if "until" in marker else _get_left_at(session_id, marker)
                if until is not None:
                    out.append((marker["since"], until))
    elif marker is not None:
        out.append((marker["since"], marker["until"]))
    out += [(row["since"], row["until"]) for row in _load_inline_log(session_id)]
    return out


def is_before_inline_end(session_id: str, at: float) -> bool:
    """Does an inline stretch end after `at`, or go on now? What the daemon began or was asked at `at` is then not its
    to do any more: the agent had the chat since, and was told what had no answer (O5, O7).
    OSError when nobody can tell (`inline_intervals`)."""
    return any(until is None or at < until for _since, until in inline_intervals(session_id))


def inline_notice(
    track_work: "str | Path", write_summary: "str | Path", edit_notes: "str | Path", *, bridge: bool,
    read_only: bool = False, budget: bool = False,
) -> str:
    """`INLINE_NOTICE` naming the skill files the agent records by, in
    `INLINE_SKILL_FILES` order; `bridge`:
    this machine's CLI has `probe mcp tools|call` (`INLINE_READS`), else it is
    too old to read Probe inline (`INLINE_READS_OLD_CLI`)."""
    reads = INLINE_READS if bridge else INLINE_READS_OLD_CLI
    prefix = ALLOWANCE_SPENT + " Probe switched to inline automatically. " if budget else ""
    if read_only:
        return prefix + ("Probe is `read only (inline)` for this conversation: the daemon is off, and you read "
                         "Probe yourself. Record nothing new; the researcher's read-only choice stays in effect. " + reads)
    return prefix + INLINE_NOTICE.format(
        track_work=track_work, write_summary=write_summary, edit_notes=edit_notes, reads=reads
    )


def _inline_shown_path(session_id: str) -> Path:
    return state_path(session_id).with_suffix(INLINE_SHOWN_SUFFIX)


def inline_notice_due(session_id: str) -> "float | None":
    """The stretch's `since` when the session is inline and the agent has not
    been told about THIS stretch, else None. Once per stretch, so a researcher's
    switch from a terminal or pi reaches the agent at its next chance."""
    marker = _open_marker(session_id)
    if marker is None:
        return None
    try:
        shown = float(_inline_shown_path(session_id).read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        shown = None
    # Compared as numbers: pi's extension writes this file too, in its own spelling.
    return None if shown == marker["since"] else marker["since"]


def mark_inline_shown(session_id: str, since: float) -> None:
    """Best effort: the agent was told about the stretch that began at `since`."""
    _publish_atomically(_inline_shown_path(session_id), repr(since) + "\n")


def forget_inline_shown(session_id: str) -> None:
    """A compaction or resume took the notice, and the skills sent after it,
    out of the agent's context: the next chance tells it again."""
    for path in (_inline_shown_path(session_id), _inline_skills_path(session_id)):
        try:
            path.unlink()
        except OSError:
            pass


# ---------------------------------------------------------------------------
# THE SKILLS, WHOLE (notes parity N1, 2026-10-28)
# ---------------------------------------------------------------------------
#
# The daemon's writer reads the three skills it records by whole in every run
# (`daemon/bite.py` SHARED_SKILLS); an inline agent was only told where they
# are, and one read track-work and never edit-notes. So an inline agent gets
# the same text the daemon's loader renders for a main agent
# (`bite.skills_text(SHARED_SKILLS, reader="main-agent")`), from the plugin's
# `inline/` copies. Claude Code saves hook context over 10,000 characters to a
# file and shows 2,000 of it, and Codex any over ~2,500 tokens, so it goes in
# parts of at most INLINE_SKILLS_PART_CHARS, one per hook event that reaches the
# model, from the inline notice on. `<sid>.inline-skills` holds
# `{"since": <the stretch's since>, "next": <part>, "of": <parts>}`; a new stretch, a
# compaction or a resume starts again at part 1 (`forget_inline_shown`).
# Never in `read only (inline)`: the skills are how to record.

INLINE_SKILLS_SUFFIX = ".inline-skills"
INLINE_SKILLS_PART_CHARS = 7_000
INLINE_SKILLS_PART = "Probe skills you record by (part {n} of {of}{more}):\n\n{text}"


def _inline_skills_path(session_id: str) -> Path:
    return state_path(session_id).with_suffix(INLINE_SKILLS_SUFFIX)


def _skill_body(text: str) -> str:
    """A SKILL.md without its front matter (`skill_versions.split_front_matter`)."""
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end >= 0:
            cut = text.find("\n", end + 1)
            text = text[cut + 1:] if cut >= 0 else ""
    return text.strip()


def inline_skills_text(root: "str | Path", render: "Callable[[Path], str] | None" = None) -> str:
    """The skills in INLINE_SKILL_FILES under `root`, as the daemon's loader
    joins them (`bite.skills_text`); "" when none can be read."""
    out = []
    for name in INLINE_SKILL_FILES:
        try:
            path = Path(root) / name
            text = render(path.parent) if render else path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        out.append(f"# Skill: {name.split('/', 1)[0]}\n\n{_skill_body(text)}")
    return "\n\n".join(out)


def split_parts(text: str, limit: int = INLINE_SKILLS_PART_CHARS) -> "list[str]":
    """`text` in pieces of at most `limit` characters that join back into it,
    cut before a heading where one fits, else at a blank line, else at a line."""
    parts: "list[str]" = []
    while len(text) > limit:
        window = text[: limit + 1]
        cut = max(window.rfind("\n#"), 0) or max(window.rfind("\n\n"), 0) or max(window.rfind("\n"), 0)
        if cut <= limit // 4:
            cut = max(window.rfind("\n\n"), window.rfind("\n"))
        cut = cut + 1 if cut > 0 else limit
        parts.append(text[:cut])
        text = text[cut:]
    if text:
        parts.append(text)
    return parts


def _get_recording_since(session_id: str, is_agent_profile: bool) -> "float | int | None":
    """A real recording stretch only. Agent-profile on has a state file but no inline marker."""
    if not valid_session_id(session_id) or is_read_only_seat() or session_state(session_id) != STATE_FULL:
        return None
    marker = _open_marker(session_id, STATE_FULL)
    if marker is not None:
        return marker["since"]
    if is_agent_profile and session_profile(session_id) != RECORDER_DAEMON:
        try:
            return state_path(session_id).stat().st_mtime_ns
        except OSError:
            pass
    return None


def next_inline_skills_part(session_id: str, root: "str | Path", *, is_agent_profile: bool = False,
                            render: "Callable[[Path], str] | None" = None) -> "str | None":
    """The next part of the skills for a full inline session (`is_inline`, not
    read-only), wrapped in INLINE_SKILLS_PART, and marked sent; None when every
    part went or there is none."""
    since = _get_recording_since(session_id, is_agent_profile)
    if since is None:
        return None
    path = _inline_skills_path(session_id)
    # Locked: parallel tool calls each run this hook, and both reading part 2
    # as next would send it twice.
    with _StateLock(session_id, path.with_suffix(INLINE_SKILLS_SUFFIX + "-lock")):
        try:
            sent = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            sent = {}
        if not (isinstance(sent, dict) and sent.get("since") == since):
            sent = {}
        index, total = sent.get("next"), sent.get("of")
        index = index if isinstance(index, int) and not isinstance(index, bool) and index >= 0 else 0
        if isinstance(total, int) and index >= total:
            return None  # all sent: the skill files are not read again
        parts = split_parts(inline_skills_text(root, render))
        if index >= len(parts):
            return None
        if not _publish_atomically(path, json.dumps({"since": since, "next": index + 1,
                                                     "of": len(parts)}) + "\n"):
            return None
    return format_inline_skills_part(parts, index)


def format_inline_skills_part(parts: "list[str]", index: int) -> str:
    more = ", the rest comes with your next steps" if index + 1 < len(parts) else ""
    return INLINE_SKILLS_PART.format(n=index + 1, of=len(parts), more=more, text=parts[index].strip("\n"))



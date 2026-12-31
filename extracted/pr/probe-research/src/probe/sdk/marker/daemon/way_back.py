# ---------------------------------------------------------------------------
# THE WAY BACK: inline an auto chat's agent took by itself ends by itself, at the person's next message: the chat goes
# back to the mode it was in. To `on` only once its Probe daemon can run (agent-feedback-12-29 T5, one-off commands 12-30)
# ---------------------------------------------------------------------------

#: Down again this soon after it came back: the chat stays inline until `/probe on`, so it never flips all day.
RETURN_AGAIN_AFTER_S = 3600.0
#: Why a worker that ends for its successor let go of the write lease: it can land after that one's launch.
_LATE_REASONS = (LEASE_STOPPED, DAEMON_HANDOVER)
#: The marker `reason`s of a stretch that ends by itself (`end_agents_inline`).
_ENDING_REASONS = (DAEMON_DOWN_INLINE_REASON, AGENT_INLINE_REASON)
#: What a marker says of why its stretch ends by itself (`_load_agents_reason`).
_ENDING_KEYS = ("reason", "refused_key")


def _load_agents_reason(session_id: str) -> "dict | None":
    """What the marker of the agent's own inline says of why it began: AGENT_INLINE_REASON, or, while this chat's Probe
    daemon is down, DAEMON_DOWN_INLINE_REASON and which key was refused (`refused_key`) when that is why: the one the
    worker's release names, since the person may have saved another meanwhile. None out of an `on` whose allowance is
    spent: that stretch stays (`BUDGET_INLINE_REASON`)."""
    outage = get_daemon_outage(session_id)
    if outage == "budget":
        return None
    if outage is None:
        return {"reason": AGENT_INLINE_REASON}
    key_id = ((read_lease(session_id) or {}).get("refused_key") or get_daemon_key_id()) if outage == "unauthorized" else ""
    return {"reason": DAEMON_DOWN_INLINE_REASON, **({"refused_key": key_id} if key_id else {})}


def _keep_inline(session_id: str) -> bool:
    """A person asked for the inline this chat is already in: it no longer ends by itself. False when that could not be
    read or written, so it still would. `_StateLock` held."""
    try:
        marker = _load_open_marker(session_id)
    except OSError:
        return False
    if marker is None or marker.get("reason") not in _ENDING_REASONS:
        return True
    marker = {key: value for key, value in marker.items() if key not in _ENDING_KEYS}
    return _publish_atomically(inline_path(session_id), json.dumps(marker) + "\n")


def _has_just_returned(session_id: str, at: float) -> bool:
    """Did an earlier outage's stretch end less than RETURN_AGAIN_AFTER_S before `at`? A log nobody can read counts as
    yes: the chat stays inline."""
    try:
        rows = _load_inline_log(session_id)
    except OSError:
        return True
    return any(row.get("reason") == DAEMON_DOWN_INLINE_REASON and at - row["until"] < RETURN_AGAIN_AFTER_S
               for row in rows)


def _has_stuck_worker(session_id: str) -> bool:
    """May a worker of this chat still run, stuck, and yet wake? One that never let go of the write lease (a worker
    that sees the chat inline releases it with a reason and ends), its process not known gone; or a launch that never
    took its own (`_is_stuck_starting`): the lease is older than the Probe service's last word on a worker, or its
    reason is one an old worker writes after its successor's launch (`_LATE_REASONS`)."""
    lease, stamp = read_lease(session_id), read_worker_stamp(session_id)
    reason = lease.get("reason") if lease is not None else None
    if lease is None or reason in _LATE_REASONS or (
            stamp is not None and stamp["at"] >= (_finite(lease.get("renewed_at")) or float(lease["expires_at"]))):
        return _is_stuck_starting(session_id)
    return not reason and not _is_lease_pid_gone(session_id)


def will_return_by_itself(session_id: str, reason: "str | None") -> bool:
    """Would a chat whose agent goes inline now over outage `reason` go back by itself later? Asked before the
    switch, for the line the person reads. Never on Windows, where no Probe daemon runs."""
    return (os.name != "nt" and reason not in (None, "budget") and session_profile(session_id) == RECORDER_DAEMON
            and is_auto_chat(session_id) and not _is_kept_down(session_id)
            and not _has_just_returned(session_id, time.time()))


def get_way_back(session_id: str) -> "str | None":
    """The stored state this chat goes back to now: the one its agent left, for an inline the agent took by itself in a
    chat still auto. `on` only when its Probe daemon can run and record (after a refused key, with another one). None:
    it stays. Files and a pid check only: a prompt hook asks it."""
    marker = _open_marker(session_id)
    if marker is None or marker.get("reason") not in _ENDING_REASONS or not is_auto_chat(session_id):
        return None
    if marker["from"] != STATE_DAEMON:
        return marker["from"]
    is_outage = marker["reason"] == DAEMON_DOWN_INLINE_REASON
    can_run = (session_profile(session_id) == RECORDER_DAEMON
               and not (is_outage and _has_just_returned(session_id, marker["since"]))
               and not is_read_only_seat() and not is_daemon_budget_spent()
               and get_daemon_key_id() not in ("", marker.get("refused_key"))
               and _is_service_running(session_id) is True and not _is_kept_down(session_id)
               and not _has_stuck_worker(session_id))
    return STATE_DAEMON if can_run else None


def end_agents_inline(session_id: str) -> "str | None":
    """Put this chat back in the mode its agent left (`get_way_back`), asked again under the chat's lock: a `/probe`
    typed at the same moment wins. The chat stays the agent's (auto). The state it landed in, or None."""
    if not valid_session_id(session_id) or get_way_back(session_id) is None:
        return None
    with _StateLock(session_id):
        state = get_way_back(session_id)
        if state is None or _set_session_state_locked(session_id, state, None, explicit=True) != state:
            return None
        save_agent_move(session_id, state, is_auto=True)
    swap_waiting_told(session_id, "", should_create=False)  # the next outage is told, even one that reads the same
    return state

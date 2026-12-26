#: `<sid>.unrecorded`: `probe session state` could not start recording this chat: `{"reason": <why>, "at": <unix
#: seconds>}`. Nobody clears it: it counts only while it is the chat's newest news (`is_start_blocked`).
UNRECORDED_SUFFIX = ".unrecorded"


def get_unrecorded_path(session_id: str) -> Path:
    return sessions_dir() / (session_id + UNRECORDED_SUFFIX)


def write_unrecorded(session_id: str, reason: str, now: "float | None" = None) -> bool:
    """Record that this chat's recording could not start, and why. True when it landed; never raises."""
    if not valid_session_id(session_id):
        return False
    record = {"reason": reason, "at": time.time() if now is None else now}
    try:
        return _publish_atomically(get_unrecorded_path(session_id), json.dumps(record) + "\n")
    except OSError:
        return False


def _read_unrecorded_at(session_id: str) -> "float | None":
    """When this chat's recording last could not start, or None (no fact, or one that won't read)."""
    if not valid_session_id(session_id):
        return None
    try:
        data = json.loads(get_unrecorded_path(session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    at = data.get("at") if isinstance(data, dict) else None
    return float(at) if isinstance(at, (int, float)) and not isinstance(at, bool) and abs(at) < math.inf else None


def is_start_blocked(session_id: str) -> bool:
    """Could this chat's recording not start, with no start since: is `<sid>.unrecorded` newer than its lease and its
    worker stamp, and does the Probe service not record it now? A tie is a start: it always wins."""
    at = _read_unrecorded_at(session_id)
    if at is None:
        return False
    stamp, lease = read_worker_stamp(session_id), read_lease(session_id)
    if stamp is not None and stamp["at"] >= at:
        return False
    try:
        written = 0.0 if lease is None else float(lease.get("renewed_at") or lease["expires_at"])
    except (TypeError, ValueError, OverflowError):
        written = float(lease["expires_at"])
    return written < at and not _is_recorded_now(session_id)

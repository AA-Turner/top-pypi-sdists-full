# ---------------------------------------------------------------------------
# WHAT PROBE SENT THE PROBE TEAM, AND WHETHER THE PERSON WAS TOLD (agent-feedback-setting D20-D24)
# ---------------------------------------------------------------------------
#
#     <state>/probe/feedback-sent.json    {"sent": [ENTRY, ...]}
#     ENTRY = {"id", "kind", "summary", "session", "account", "at", "told"}
#
# A send that landed adds one entry; the first of these takes its line: the end-of-turn hook of the chat that sent it,
# the agent's own reply (`take_sent_line`), a later session start, or a `probe` command a person types. Told entries
# stay until SENT_KEEP_S: the command and a flush can both land one note, and the second must add nothing. Nothing
# here ever fails a send or a turn.

SENT_FILENAME = "feedback-sent.json"
SENT_NOTE = "note"
SENT_REPORT = "report"
SENT_KINDS = (SENT_NOTE, SENT_REPORT)
SENT_KEEP_S = 14 * 86400
#: A line its own chat has not told after this long is any session start's or terminal's to tell.
SENT_LEFT_AFTER_S = 30 * 60
#: How long a send or a hook waits for the file's lock.
SENT_LOCK_WAIT_S = 1.0
_SENT_LOCK_PAUSE_S = 0.02
SENT_ACCOUNT_CHARS = 16
#: A note's summary, as its line shows it.
SUMMARY_MAX_WORDS = 10
SUMMARY_MAX_CHARS = 80

NOTICE_SENT = "[Probe] sent product feedback."
NOTICE_SENT_SUMMARY = "[Probe] sent product feedback: {summary}"
NOTICE_SENT_MANY = "[Probe] sent {count} product feedback notes."
NOTICE_SENT_MANY_SUMMARY = "[Probe] sent {count} product feedback notes. Latest: {summary}"
NOTICE_REPORT = "[Probe] sent a crash report to the Probe team."
NOTICE_REPORTS = "[Probe] sent {count} crash reports to the Probe team."
#: Where the person sees no hook line, the agent passes it on: in its reply to the send, or from its session's start.
SAY_SENT_LINE = "Add this line to your final reply: {line}"
#: The same request at a session's start, one line per kind.
SAY_SENT_LINES = "Add to your next reply, exactly as written:\n{lines}"


def cut_summary(text: object) -> "str | None":
    """A note's summary as its line shows it: one line, at most 10 words and 80 characters; None for nothing."""
    words = str(text or "").split()[:SUMMARY_MAX_WORDS]
    short = " ".join(words)
    if len(short) > SUMMARY_MAX_CHARS:
        short = short[:SUMMARY_MAX_CHARS + 1].rsplit(" ", 1)[0][:SUMMARY_MAX_CHARS]
    return short or None


def get_sent_path() -> Path:
    return state_dir() / SENT_FILENAME


class _SentLock:
    """The file's lock, tried for SENT_LOCK_WAIT_S at most (`_StateLock` waits for ever). OSError when it is not
    free. No flock provider: unlocked."""

    def __init__(self) -> None:
        self.fd: "int | None" = None

    def __enter__(self) -> "_SentLock":
        module = _fcntl()
        if module is None:
            return self
        path = get_sent_path().with_name(SENT_FILENAME + ".lock")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(str(path), os.O_CREAT | os.O_RDWR, 0o600)
        end = time.monotonic() + SENT_LOCK_WAIT_S
        while True:
            try:
                module.flock(self.fd, module.LOCK_EX | module.LOCK_NB)
                return self
            except OSError:
                if time.monotonic() >= end:
                    self._close()
                    raise
            time.sleep(_SENT_LOCK_PAUSE_S)

    def __exit__(self, *exc: object) -> None:
        self._close()

    def _close(self) -> None:
        fd, self.fd = self.fd, None
        if fd is not None:
            os.close(fd)  # closing gives the lock back


def _load_sent(now: float) -> list:
    """The entries kept, oldest first; an unreadable file reads as none, and the next write replaces it."""
    try:
        data = json.loads(get_sent_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    entries = data.get("sent") if isinstance(data, dict) else None
    return [entry for entry in entries if isinstance(entry, dict) and isinstance(entry.get("id"), str)
            and entry.get("kind") in SENT_KINDS and _finite(entry.get("at")) is not None
            and now - entry["at"] < SENT_KEEP_S] if isinstance(entries, list) else []


def _save_sent(entries: list) -> bool:
    return _publish_atomically(get_sent_path(), json.dumps({"sent": entries}) + "\n")


def make_account_id(base_url: "str | None", token_digest: str) -> str:
    """A login as a sent line's entry holds it: its server (none named: Probe's own) and its key's digest, never the
    key."""
    return f"{get_key_server(base_url or DEFAULT_SERVER)} {token_digest[:SENT_ACCOUNT_CHARS]}"


def _is_run_key_in_use() -> bool:
    """Does `probe` here send as a job's PROBE_RUN_TOKEN: a whole one, for this process's run (as
    `settings.read_env_token` reads it, which the hooks' copy of this file cannot import)?"""
    import base64  # noqa: PLC0415 -- off the status line's path

    token = os.environ.get("PROBE_RUN_TOKEN", "").strip()
    parts = token.split(".")
    if "PROBE_TOKEN" in os.environ or not token.startswith("probe_run_") or len(parts) != 3:
        return False
    try:
        claims = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    except ValueError:
        return False
    run_id = claims.get("rid") if isinstance(claims, dict) else None
    wanted = os.environ.get("PROBE_RUN_ID", "").strip()
    return isinstance(run_id, str) and bool(run_id) and wanted in ("", run_id)


def _get_sent_account() -> "str | None":
    """The login this chat's `probe` would send as (`make_account_id`): PROBE_TOKEN, else the config's key. None
    signed out, unreadable, or under a team's or a run's key."""
    import hashlib  # noqa: PLC0415 -- off the status line's path

    try:
        context = get_active_context()
    except Exception:  # noqa: BLE001 -- no account then: a left line goes without its summary
        return None
    env_token = os.environ.get("PROBE_TOKEN", "").strip()
    if not env_token and (os.environ.get("PROBE_SERVICE_TOKEN") or _is_run_key_in_use()):
        return None
    token = env_token or context.get("token")
    if not isinstance(token, str) or not token:
        return None
    return make_account_id(os.environ.get(BASE_URL_ENV) or context.get("base_url"), hashlib.sha256(token.encode()).hexdigest())


def record_feedback_sent(entry_id: str, kind: str, *, summary: "str | None" = None, session: "str | None" = None,
                         account: "str | None" = None, now: "float | None" = None) -> None:
    """`entry_id` (one per login: `feedback.make_sent_id`, or a report's own id) reached the Probe team: owed one line,
    unless it is here already. `session`: the chat that sent it; None for one no chat sent. `account`: the login it was
    sent as (`make_account_id`), whose later chats may read the summary. Never raises."""
    at = time.time() if now is None else now
    try:
        with _SentLock():
            entries = _load_sent(at)
            if any(entry["id"] == entry_id for entry in entries):
                return
            entries.append({"id": entry_id, "kind": kind, "summary": cut_summary(summary),
                            "session": session if valid_session_id(session or "") else None,
                            "account": account, "at": at, "told": False})
            _save_sent(entries)
    except Exception:  # noqa: BLE001 -- a line lost never costs the send
        pass


def _take_sent(is_owed: "Callable[[dict, float], bool]", now: "float | None" = None, *,
               is_left: bool = False) -> list:
    """The lines of the untold entries `is_owed` picks, one per kind, marked told. None that could not be marked:
    they would be told again. Never raises."""
    at = time.time() if now is None else now
    try:
        if not get_sent_path().is_file():
            return []  # nothing was ever sent here: no lock, no wait
        if not any(not entry.get("told") and is_owed(entry, at) for entry in _load_sent(at)):
            return []
        with _SentLock():
            entries = _load_sent(at)
            taken = [entry for entry in entries if not entry.get("told") and is_owed(entry, at)]
            for entry in taken:
                entry["told"] = True
            if not taken or not _save_sent(entries):
                return []
            return _make_sent_lines(_drop_other_accounts_summaries(taken) if is_left else taken)
    except Exception:  # noqa: BLE001 -- told at the next chance
        return []


def _drop_other_accounts_summaries(entries: list) -> list:
    """The entries as a chat that sent none of them may read them: another account's (or an unknown one's) with no
    summary, since this chat may be another team's."""
    account = _get_sent_account()
    return [entry if account is not None and entry.get("account") == account else {**entry, "summary": None}
            for entry in entries]


def _make_sent_lines(entries: list) -> list:
    notes = [entry for entry in entries if entry["kind"] == SENT_NOTE]
    reports = [entry for entry in entries if entry["kind"] == SENT_REPORT]
    lines = []
    if notes:
        summary = cut_summary(notes[-1].get("summary"))
        one, many = (NOTICE_SENT_SUMMARY, NOTICE_SENT_MANY_SUMMARY) if summary else (NOTICE_SENT, NOTICE_SENT_MANY)
        lines.append((one if len(notes) == 1 else many).format(count=len(notes), summary=summary))
    if reports:
        lines.append(NOTICE_REPORT if len(reports) == 1 else NOTICE_REPORTS.format(count=len(reports)))
    return lines


def take_sent_lines(session_id: str) -> list:
    """What this chat sent and its person was not told: its end-of-turn line."""
    return _take_sent(lambda entry, _at: entry.get("session") == session_id)


def take_left_sent_lines() -> list:
    """What no chat will tell: sent by none, or untold SENT_LEFT_AFTER_S later (its chat may still be mid-turn
    before that). A session start's line, or a person's terminal's."""
    return _take_sent(lambda entry, at: not entry.get("session") or at - entry["at"] >= SENT_LEFT_AFTER_S,
                      is_left=True)


def take_sent_line(entry_id: str) -> "str | None":
    """One entry's line, for the agent that sent it to pass on; None when it was told already."""
    lines = _take_sent(lambda entry, _at: entry["id"] == entry_id)
    return lines[0] if lines else None


def restore_sent_line(entry_id: str) -> None:
    """A line taken for a caller who had stopped waiting: owed again. Never raises."""
    try:
        with _SentLock():
            entries = _load_sent(time.time())
            for entry in entries:
                if entry["id"] == entry_id:
                    entry["told"] = False
            _save_sent(entries)
    except Exception:  # noqa: BLE001 -- the line is lost, never the send
        pass

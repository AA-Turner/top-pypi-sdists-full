# ---------------------------------------------------------------------------
# A read-only seat: the person may read the team's Probe, never write to it
# ---------------------------------------------------------------------------
#
# The CLI and the Probe service save the server's word beside the config
# (`foundation/read_only_seat`, team-seats D23), one entry per login by its key's
# fingerprint. The switch keeps the state it was given: with the mark no chat has a
# daemon, records or writes, and once the seat changes the chat is as it was.

SEAT_FILENAME = "read-only-seat.json"
#: What an `on` or `read` chat is called while the mark stands.
SEAT_STATE_WORD = "read only (your seat)"
#: What a refused command says, on one line. `{message}` is the server's sentence.
SEAT_DENY = "`{matched}` was refused before it ran: {message} You can still read Probe."
#: What the agent hears of the seat at a chat's start and on a switch move.
SEAT_AGENT_LINE = "{message} Nothing in this chat is recorded, and `probe ask` is unavailable. You can still read Probe."


def load_read_only_seat() -> "str | None":
    """The server's sentence when this computer's login is a read-only person's, else None. One failed `stat` where no
    login is marked. Never raises."""
    try:
        text = config_path().with_name(SEAT_FILENAME).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None
    try:
        import hashlib  # noqa: PLC0415 -- off the status line's path

        token = get_active_context().get("token")
        entry = json.loads(text)["seats"].get(hashlib.sha256(token.encode("utf-8")).hexdigest()) if token else None
        if not entry:
            return None
        str(entry["base_url"]), float(entry["at"])  # an entry without one of them is no mark (`load_seat_mark`)
        return str(entry["message"])
    except Exception:  # noqa: BLE001 -- a mark that cannot be read is no mark: the server refuses anyway
        return None


def is_read_only_seat() -> bool:
    return load_read_only_seat() is not None


def get_seat_agent_line(session_id: str) -> "str | None":
    """What the agent is told while the mark stands; how to read too, where the lean plugin gives it no MCP tools
    (`INLINE_READS`). None without a mark."""
    message = load_read_only_seat()
    if message is None:
        return None
    line = SEAT_AGENT_LINE.format(message=message)
    return line + " " + INLINE_READS if session_profile(session_id) == RECORDER_DAEMON else line



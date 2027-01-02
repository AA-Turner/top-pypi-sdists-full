# ---------------------------------------------------------------------------
# THIS COMPUTER'S CHATS STREAM NOW, TOLD ONCE (streaming has no switch, 2027-01-01)
# ---------------------------------------------------------------------------
#
#     <state>/probe/streaming-line.saved -> .owed -> .told     an empty file, renamed on
#
# For a computer whose person no approval page told: an agent's install on a terminal's sign-in, or an off someone chose
# with an older Probe. What starts the chats saves the line first, owes it once they stream, and the next chat, or the
# next `probe` command at a terminal, takes it.
# One line a computer, ever: nothing is saved over any of the three, and a page that listed it goes straight to `.told`.

STREAMING_LINE = "Probe now streams this computer's chats to your team. To stop: uninstall Probe or sign out."
STREAMING_LINE_STEPS = ("saved", "owed", "told")


def _get_streaming_line_path(step: str) -> Path:
    return state_dir() / f"streaming-line.{step}"


def save_streaming_line() -> None:
    """Chats nobody was told about are about to stream. Raises OSError: an off lifts only once its line is kept."""
    if any(_get_streaming_line_path(step).exists() for step in STREAMING_LINE_STEPS):
        return
    path = _get_streaming_line_path("saved")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(mode=0o600)


def mark_streaming_line_owed() -> None:
    """Chats stream now: a saved line is the next chat's or terminal's to say. Never raises."""
    _move_streaming_line("saved", "owed")


def skip_streaming_line() -> None:
    """An approval page listed it: the person knows, and no chat says it. Never raises."""
    try:
        told = _get_streaming_line_path("told")
        told.parent.mkdir(parents=True, exist_ok=True)
        told.touch(mode=0o600)
        for step in ("saved", "owed"):
            _get_streaming_line_path(step).unlink(missing_ok=True)
    except OSError:
        pass  # said once more than needed, never once too few


def take_streaming_line() -> "str | None":
    """The line, for the one chat that says it; None when nothing is owed. Never raises."""
    return STREAMING_LINE if _move_streaming_line("owed", "told") else None


def _move_streaming_line(step: str, next_step: str) -> bool:
    """One rename: of two chats starting together, one takes the line."""
    try:
        os.rename(_get_streaming_line_path(step), _get_streaming_line_path(next_step))
    except OSError:
        return False
    return True

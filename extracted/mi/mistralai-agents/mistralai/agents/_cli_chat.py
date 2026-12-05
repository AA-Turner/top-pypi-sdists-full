"""The terminal side of `agents chat`: the message read at the prompt, and the turn as it runs.

A turn shows the reply as it streams, tool calls dimmed, approvals as a prompt. Kept out of `_cli_app.py`,
which registers the commands and orchestrates them, so this terminal layer stands alone: the "Agent is
responding…" indicator and its lifecycle included.
"""

import logging
import select
import sys
from typing import TYPE_CHECKING

import typer
from rich.console import Console

from mistralai.agents._cli_commands._shared import can_prompt

if TYPE_CHECKING:
    from rich.live import Live

    from mistralai.vibe.harness.app_server.session import ApprovalCallback
    from mistralai.vibe_agents.sdk.app.chat import ApprovalAnswer


# Lines that reach the program within this delay of the last one were pasted with it: no one types that fast.
_PASTE_GAP_SECONDS = 0.05


def read_message(console: Console) -> str:
    """Read one message at the chat prompt: the line Enter sends, with the other lines of a paste.

    On a terminal, readline reads the line: in the terminal's own line mode, the kernel holds at most one
    buffer of a line (1 KB on macOS), so a longer one is cut and its Enter dropped. A paste reaches the
    program at once, so lines already waiting when one is read belong to it.
    Raises EOFError on Ctrl+D and KeyboardInterrupt on Ctrl+C, as `input()` does.
    """
    if not _line_editing():
        return console.input("[bold cyan]> [/bold cyan]")
    # readline prints the prompt itself to place the cursor. Uncolored: libedit, the readline of macOS and of
    # uv's Pythons, misplaces a color's escape sequences even when they are marked.
    lines = [input("> ")]
    while _more_pasted():
        lines.append(input("… "))
    return "\n".join(lines)


def _more_pasted() -> bool:
    """Whether more of a paste waits to be read, its last line included: a paste rarely ends with a newline."""
    import termios  # noqa: PLC0415 - not on Windows, which has no readline either
    import tty  # noqa: PLC0415

    # Between two lines, readline leaves the terminal in its line mode, where `select` sees only whole lines.
    # TCSANOW, unlike the default TCSAFLUSH, keeps what waits to be read.
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    tty.setcbreak(fd, termios.TCSANOW)
    try:
        return bool(select.select([fd], [], [], _PASTE_GAP_SECONDS)[0])
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, saved)


def _line_editing() -> bool:
    """Whether `input()` reads through readline: on a terminal, where the platform has it (not Windows)."""
    # `input()` uses readline only when both ends are a terminal.
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return False
    try:
        import readline  # noqa: F401, PLC0415 - importing it is what makes `input()` use it
    except ImportError:
        return False
    return True


class _TerminalChat:
    """Renders a turn in the terminal: the reply as it streams, tool calls dimmed, approvals as a prompt.

    Every value comes from the agent or the model, so it is appended to a `Text` as plain text: passed as a
    markup string, a `[/dim]` in a tool argument would raise, and other tags would restyle the output.
    """

    def __init__(self, console: Console, *, tools_write_here: bool = True) -> None:
        self._console = console
        # Shown while the agent works and nothing is printed, so a slow model call does not look like a hang.
        self._waiting: Live | None = None
        self._in_turn = False
        # In local chat the agent's tools run in this process and may write to the terminal: a print, a progress
        # bar, a subprocess. The indicator is down while one runs, so their output reads as it would without it.
        self._tools_write_here = tools_write_here
        self._tools_running = 0
        # Python's handler for warnings no handler takes, while the indicator stands in for it.
        self._replaced_last_resort: logging.Handler | None = None

    def turn_started(self) -> None:
        self._in_turn = True
        self._tools_running = 0
        self._wait()

    def turn_ended(self) -> None:
        self._in_turn = False
        self._tools_running = 0
        self._stop_waiting()

    def _wait(self) -> None:
        # Never mid-reply: the reply's line is still open.
        if not self._in_turn or self._tools_running or self._waiting is not None or not self._animates():
            return
        from rich.live import Live  # noqa: PLC0415
        from rich.spinner import Spinner  # noqa: PLC0415

        # Lines printed through the console go above it, so it stays up across tool calls. The process's streams
        # are left alone: code the chat does not own writes to them, and rich's stand-in for them reads that
        # text as markup and breaks lines a progress bar redraws.
        self._waiting = Live(
            Spinner("dots", "Agent is responding…"),
            console=self._console,
            transient=True,
            redirect_stdout=False,
            redirect_stderr=False,
        )
        self._waiting.start()
        self._log_above()

    def _log_above(self) -> None:
        """Print the warnings logged while the indicator shows, such as the SDK's own, above it.

        Python prints a warning no handler takes with `logging.lastResort`, on stderr: on the indicator's row,
        where a frame of it would stay. While it shows, that warning goes through the console instead, when
        stderr is the terminal too; otherwise it stays on stderr, so `2>file` still catches it. A handler the
        program set up keeps its own stream.
        """
        if not sys.stderr.isatty() or logging.lastResort is None:
            return
        console = self._console
        fallback = logging.lastResort

        class _AboveTheIndicator(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                from rich.text import Text  # noqa: PLC0415

                try:
                    console.print(Text(self.format(record)), soft_wrap=True)
                except Exception:  # noqa: BLE001 - a log line must not break the turn
                    fallback.handle(record)

        self._replaced_last_resort = fallback
        logging.lastResort = _AboveTheIndicator(fallback.level)

    def _animates(self) -> bool:
        """Only a real terminal gets the animation: not a pipe, even with FORCE_COLOR, nor a dumb terminal."""
        return self._console.is_interactive and self._console.file.isatty()

    def _stop_waiting(self) -> None:
        if self._replaced_last_resort is not None:
            logging.lastResort = self._replaced_last_resort
            self._replaced_last_resort = None
        if self._waiting is not None:
            self._waiting.stop()
            self._waiting = None

    def _print(self, *parts: tuple[str, str]) -> None:
        from rich.text import Text  # noqa: PLC0415

        from mistralai.vibe_agents.sdk.app.runtime_logs import terminal_safe  # noqa: PLC0415

        # Plain Text stops Rich markup, not escape sequences: a tool name or argument from the model could still
        # carry one, so each part is cleaned before it is printed. One line each, so none can forge another.
        # A waiting indicator stays: the line prints above it, as the agent works on.
        self._console.print(Text.assemble(*((terminal_safe(text), style) for text, style in parts)), soft_wrap=True)
        # A line of its own is done: the agent works on, until its reply streams or the turn ends.
        self._wait()

    def reply(self, text: str) -> None:
        self._stop_waiting()
        self._console.print(text, end="", markup=False, highlight=False, soft_wrap=True)

    def reply_done(self) -> None:
        self._console.print()
        self._wait()

    def tool_call(self, name: str, arguments: object) -> None:
        import json  # noqa: PLC0415

        rendered = json.dumps(arguments, ensure_ascii=False) if arguments not in (None, {}) else ""
        if len(rendered) > 200:
            rendered = f"{rendered[:199]}…"
        if self._tools_write_here:
            # Counted first: the line prints above the indicator, which then goes until the tool is done.
            self._tools_running += 1
        self._print((f"→ {name}", "dim"), (f" {rendered}" if rendered else "", "dim"))
        if self._tools_running:
            self._stop_waiting()

    def tool_partial_result(self, name: str, text: str) -> None:
        # One line per update: the last line of a result that grows, such as an answer written so far.
        lines = [line for line in text.splitlines() if line.strip()]
        if not lines:
            return
        shown = lines[-1].strip()
        if len(shown) > 200:
            shown = f"{shown[:199]}…"
        self._print((f"⋯ {name}: {shown}", "dim"))

    def tool_result(self, name: str, error: str | None) -> None:
        self._tools_running = max(0, self._tools_running - 1)
        if error is None:
            self._print((f"← {name} done", "dim"))
        else:
            self._print((f"← {name} failed:", "red"), (f" {error}", ""))

    def ask_approval(self, callback: "ApprovalCallback") -> "ApprovalAnswer":
        import json  # noqa: PLC0415

        from mistralai.vibe_agents.sdk.app.chat import ApprovalAnswer  # noqa: PLC0415

        tool = callback.name or callback.tool_id
        self._print((f"? Allow {tool}?" if tool else f"? {callback.title}", "bold yellow"))
        if callback.input not in (None, {}):
            self._print((f"  {json.dumps(callback.input, ensure_ascii=False)}", ""))
        if not can_prompt():
            self._print(("  No terminal to ask in: denied.", ""))
            return ApprovalAnswer.DENY
        # A hook's approval keeps no grant for the session, so the Session refuses a session-wide allow.
        # That grant covers only the same tool with the same arguments: another call asks again.
        offers_session = callback.hook is None
        options = "[y]es once / [a]lways with these arguments / [n]o" if offers_session else "[y]es once / [n]o"
        # No animation over the question: the agent waits for the answer, not the other way round. On Ctrl+C
        # the turn ends, so the indicator only comes back once answered.
        self._stop_waiting()
        choice = typer.prompt(f"  {options}", default="n").strip().lower()
        self._wait()
        if choice in ("y", "yes"):
            return ApprovalAnswer.ONCE
        if offers_session and choice in ("a", "always"):
            return ApprovalAnswer.SESSION
        return ApprovalAnswer.DENY

    def notice(self, message: str) -> None:
        self._print((message, "yellow"))

    def turn_failed(self, message: str) -> None:
        self._end((f"The turn failed: {message}", "red"))

    def turn_cancelled(self, reason: str | None) -> None:
        # A cancel from the server carries a reason; without it, it would read like the user's own Ctrl+C.
        self._end((f"Interrupted: {reason}" if reason else "Interrupted.", "dim"))

    def _end(self, line: tuple[str, str]) -> None:
        """Print the turn's last line: the agent no longer works, so the indicator goes and does not come back."""
        self.turn_ended()
        self._print(line)

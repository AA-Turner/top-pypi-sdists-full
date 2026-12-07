"""Show a running sandbox tool call's partial result.

While an operation runs, the sandbox helper may write frames on its stderr, each appending text to
fields of the call's result so far (``sandbox_helpers.partial_result_frames``). A sandbox backend
that reads that stderr as it arrives feeds it to a ``SandboxPartialResults``, which applies the
frames and reports the result so far, redacted the way the backend redacts the final result. Only
such a backend, a ``SandboxPartialResultsReader``, is asked for frames; any other shows only the
final result.
Partial results are display only: the model reads the final result.

The target of the call that runs now is a context variable, not a field of the sandbox request: a
custom sandbox never sees it. Only the host that sets a target reads it, so its type is the host's.
It has two scopes: the host sets the call's target for the whole call, and the helper route hands
it on only to the command that asked the helper for frames, so the call's other commands (staging
its request, reads, hooks) run as any other command.
"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from ...sandbox_helpers import MAX_PROCESS_OUTPUT_BYTES
from ...sandbox_helpers.partial_result_frames import (
    FIELDS,
    decode_frame,
)
from ..capabilities import (
    ActionResultReporter,
    ProvidedToolInvocationSucceeded,
)

type PartialResultsTarget = object
"""Where a host shows a call's partial results; only the host that sets it reads it."""

# Where the built-in tool call that runs now shows its partial results, if its host shows them.
_call_target: ContextVar[PartialResultsTarget | None] = ContextVar(
    "partial_results_call_target", default=None
)
# Where the sandbox command that runs now shows the frames it asked the helper for.
_command_target: ContextVar[PartialResultsTarget | None] = ContextVar(
    "partial_results_command_target", default=None
)


@contextmanager
def show_partial_results_at(target: PartialResultsTarget | None) -> Iterator[None]:
    """Let the built-in tool call that the block runs show its partial results at ``target``."""

    with _set(_call_target, target):
        yield


def call_partial_results_target() -> PartialResultsTarget | None:
    """Where the built-in tool call that runs now shows its partial results, if it shows any."""

    return _call_target.get()


@contextmanager
def show_command_partial_results_at(target: PartialResultsTarget | None) -> Iterator[None]:
    """Let the sandbox command that the block runs, which asked the helper for frames, show them at
    ``target``."""

    with _set(_command_target, target):
        yield


def command_partial_results_target() -> PartialResultsTarget | None:
    """Where the sandbox command that runs now shows its partial results, if it asked for any."""

    return _command_target.get()


@contextmanager
def _set(
    variable: ContextVar[PartialResultsTarget | None], target: PartialResultsTarget | None
) -> Iterator[None]:
    token = variable.set(target)
    try:
        yield
    finally:
        variable.reset(token)


# Above any frame the helper writes: each of its three fields holds at most its output limit, the
# command included, which grows six times at most when JSON-escaped, then a third in base64.
_MAX_FRAME_LINE_CHARS = 1_000_000


class SandboxPartialResults:
    """The result so far of one running sandbox tool call, built from the helper's frames."""

    def __init__(self, reporter: ActionResultReporter, redact: Callable[[str], str]) -> None:
        self._reporter = reporter
        self._redact = redact
        self._result: dict[str, str] = {}
        # The end of the stderr text fed so far that is not yet a whole line, in the pieces it came
        # in, joined only once its line ends.
        self._unfinished: list[str] = []
        self._unfinished_length = 0
        # Whether the rest of the current line is dropped, up to its end: too long to be a frame.
        self._skipping_line = False

    async def feed_stderr(self, text: str) -> None:
        """Apply the frames in ``text``, the next piece of the helper's stderr, and publish."""

        if self._skipping_line:
            line_end = text.find("\n")
            if line_end < 0:
                return
            text = text[line_end + 1 :]
            self._skipping_line = False
        if "\n" not in text:
            self._keep_unfinished(text)
            return
        lines = ("".join(self._unfinished) + text).split("\n")
        self._unfinished, self._unfinished_length = [], 0
        self._keep_unfinished(lines.pop())
        changed = False
        for line in lines:
            if len(line) > _MAX_FRAME_LINE_CHARS:
                continue
            appends = decode_frame(line)
            if appends is None:
                continue
            for field, appended in appends.items():
                # Each frame copies and masks every field: a forged name would add to that cost and
                # could crowd out the helper's own.
                if field not in FIELDS:
                    continue
                shown = self._result.get(field)
                # The helper sends each field up to its output limit, but a command can write frames
                # to the helper's stderr itself: past the limit, each frame would copy and mask an
                # ever longer text. The limit counts bytes, and the helper's text decoded from at
                # most that many bytes has at most as many characters.
                if shown is None:
                    self._result[field] = appended[:MAX_PROCESS_OUTPUT_BYTES]
                elif appended and len(shown) < MAX_PROCESS_OUTPUT_BYTES:
                    self._result[field] = shown + appended[: MAX_PROCESS_OUTPUT_BYTES - len(shown)]
                else:
                    continue
                changed = True
        if changed:
            # Redacting the whole text so far, not each append, also masks a secret split across
            # frames.
            await self._reporter.update(
                ProvidedToolInvocationSucceeded(
                    structured_content={
                        field: self._redact(text) for field, text in self._result.items()
                    }
                )
            )

    def _keep_unfinished(self, piece: str) -> None:
        """Keep ``piece`` as part of the line not yet ended, unless that line is too long for a
        frame: a command can write to the helper's stderr itself, with no line end, and the rest of
        such a line is then dropped up to its end."""

        self._unfinished.append(piece)
        self._unfinished_length += len(piece)
        if self._unfinished_length > _MAX_FRAME_LINE_CHARS:
            self._unfinished, self._unfinished_length = [], 0
            self._skipping_line = True

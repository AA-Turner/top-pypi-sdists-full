"""Log lines: what a job run printed, stored or live."""

from __future__ import annotations

# Python internals
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

# Current package
from dlthub_sdk._glue.context import _Ctx
from dlthub_sdk._glue.enums import StrEnum

if TYPE_CHECKING:
    # Typing only: domain never imports _gen at runtime.
    # Current package
    from dlthub_sdk._gen.logs.models import LogLine as LogLinePayload


class LogSource(StrEnum):
    """Who emitted a log line."""

    USER = "user"
    """The code of the user."""
    SETUP = "setup"
    """The install and build commands that prepare the job run."""
    RUNNER = "runner"
    """The runtime code that starts the code of the user and wraps it."""
    UNKNOWN = "unknown"
    """A source that this SDK version does not know."""


class LogStage(StrEnum):
    """The stage of the job run that a log line belongs to."""

    BUILD = "build"
    """The dependencies of the job install before its code runs."""
    RUN = "run"
    """The job code runs."""
    UNKNOWN = "unknown"
    """A stage that this SDK version does not know."""


class LogIoStream(StrEnum):
    """The stream that a log line went to."""

    STDOUT = "stdout"
    """Standard output."""
    STDERR = "stderr"
    """Standard error."""
    OTHER = "other"
    """Neither: an info channel of the compute backend, or a line that the runtime
    stored before it recorded streams.
    """
    UNKNOWN = "unknown"
    """A stream that this SDK version does not know."""


@dataclass(frozen=True)
class LogLine:
    """One line that a job run emitted."""

    content: str
    """Contents of the log message."""
    line_num: int
    """Position of the line in the run's log."""
    source: LogSource
    """Who emitted the line."""
    stage: LogStage
    """Stage of the run the line belongs to: `build` (installing dependencies before the
    job starts) or `run` (the job's execution).
    """
    io_stream: LogIoStream
    """Stream the line was written to: `stdout`, `stderr`, or `other` (a provider's info
    channel, or a line stored before streams were kept).
    """
    reported_at: datetime
    """Timestamp when the log was reported."""

    @staticmethod
    def _from_payload(_ctx: _Ctx[Any], payload: LogLinePayload) -> LogLine:
        return LogLine(
            content=payload.content,
            line_num=payload.line_num,
            source=LogSource(str(payload.source)),
            stage=LogStage(str(payload.stage)),
            io_stream=LogIoStream(str(payload.io_stream)),
            reported_at=payload.reported_at,
        )

"""What a timeline event is: its type, who ran it, who reported it, and which moment of the run it marks.

Each is an open word on the wire: a sender's own word is stored and shown as sent. Standard library only."""

from __future__ import annotations

from ...compat import StrEnum


class TimelineEventType(StrEnum):
    """The types our own code sends, builds or draws. Senders may use other words."""

    # The next three: the server builds them when a timeline is read and never stores one. A sender's own event may use the
    # same word: `TimelineEvent.is_built` tells them apart.
    #: The run started, paused, came back or ended.
    RUN = "run"
    #: What a machine of the run reported.
    MACHINE = "machine"
    #: A checkpoint the run saved.
    CHECKPOINT = "checkpoint"
    #: A command the run's launcher started, or its exit.
    PROCESS = "process"
    #: One step of training; the only type that needs a step number.
    STEP = "step"
    ROLLOUT = "rollout"
    TURN = "turn"
    TOOL_CALL = "tool_call"
    #: Where a long rollout's tree was cut.
    MARKER = "marker"
    #: One named stretch of a rollout or a step, both ends measured.
    PHASE = "phase"
    #: Time no phase covers: measured, its cause unknown.
    UNATTRIBUTED_GAP = "unattributed_gap"
    #: What one sample ran in. Never `rollout`: that type becomes a trial.
    ENVIRONMENT = "environment"
    SAMPLE = "sample"
    #: An error Probe's client caught, with its traceback.
    DIAGNOSTIC = "diagnostic"
    #: What the client saw of its own machine. Never `diagnostic`: it holds no traceback.
    MACHINE_EVENT = "machine_event"
    #: The same, as a client older than 2027 sends it.
    NODE_EVENT = "node_event"


class ImportedEventType(StrEnum):
    """The types an import may hold, as a rollout view draws them: a rollout holds turns, a turn holds tool calls."""

    ROLLOUT = TimelineEventType.ROLLOUT.value
    TURN = TimelineEventType.TURN.value
    TOOL_CALL = TimelineEventType.TOOL_CALL.value


class TimelineEventRole(StrEnum):
    """`attributes.role` of a `process` event: what the launcher's command was to the run."""

    #: It ran the job, so its exit is the run's.
    JOB = "job"
    #: It only submitted the job, so its exit is the submit command's.
    SUBMITTER = "submitter"


class TimelineEventExitVia(StrEnum):
    """`attributes.via` of a process's `exit` event: how our own writers saw it end. Another word is kept as sent, and is never
    read as a stop signal."""

    #: A stop signal (SIGTERM) told it to end, whatever code it then left with.
    SIGNAL = "signal"
    #: The script called `sys.exit`.
    SYS_EXIT = "sys.exit"
    #: An exception nobody caught ended it.
    EXCEPTHOOK = "excepthook"
    #: A `SystemExit` left the run's own `with` block.
    SYSTEM_EXIT = "SystemExit"
    #: Whoever closed the run gave the code: `run.finish(exit_code=...)`.
    EXIT_CODE = "exit_code"


class TimelineEventSource(StrEnum):
    """`attributes.source` of a run's own events: who reported it. None: the run's own client."""

    USER = "user"
    CLUSTER = "cluster"
    MACHINE = "machine"
    #: The server worked it out from what it already holds.
    PROBE = "probe"


class RunEventKind(StrEnum):
    """`attributes.event_kind` of a `run` event. A `machine` event holds its `MachineEventKind` there."""

    STARTED = "started"
    #: The first sign of life from inside the job.
    JOB_REPORTING = "job_reporting"
    INTERRUPTED = "interrupted"
    REOPENED = "reopened"
    ENDED = "ended"
    #: It went quiet, and was closed for that alone.
    STOPPED_SENDING = "stopped_sending"

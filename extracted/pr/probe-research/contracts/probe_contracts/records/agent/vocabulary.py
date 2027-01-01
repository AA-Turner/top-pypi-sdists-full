"""What an agent started from, and how one of its actions went."""

from __future__ import annotations

from ...compat import StrEnum


class Template(StrEnum):
    """Which defaults an agent started from."""

    NIGHT_SHIFT = "night_shift"
    RUN_DOCTOR = "run_doctor"
    CUSTOM = "custom"


class ActionStatus(StrEnum):
    PROPOSED = "proposed"  # dry run: recorded, never executed
    PENDING = "pending"  # waiting out its veto window
    VETOED = "vetoed"
    EXECUTING = "executing"  # claimed by an executor
    EXECUTED = "executed"  # done; success not yet proven
    FAILED = "failed"
    VERIFIED = "verified"  # the alert it answers resolved by verify_by (a message: answered, and runs showed it)
    ESCALATED = "escalated"  # it did not
    CLOSED = "closed"  # a message the session declined; the agent recorded why (`close_action`)


class ActionKind(StrEnum):
    """The verbs. Server kinds run here; edge kinds run inside the customer's cloud (not built yet)."""

    NOTIFY = "notify"
    MESSAGE_AGENT = "message_agent"
    WRITE_NOTE = "write_note"
    SUBMIT_JOB = "submit_job"
    RELEASE_MACHINE = "release_machine"
    RESUME_SESSION = "resume_session"

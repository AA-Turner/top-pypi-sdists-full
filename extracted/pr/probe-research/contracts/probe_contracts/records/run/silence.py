"""Why a run went quiet: it stopped sending data and left no error of its own.

Standard library only. `runs.silence_reason` holds one of these; NULL for every other run."""

from __future__ import annotations

from collections.abc import Mapping

from ...compat import StrEnum


class SilenceReason(StrEnum):
    """Most specific first: the first one the evidence proves."""

    #: A person released its machine (`probe compute disable --now`).
    MACHINE_RELEASED = "machine_released"
    #: Its cloud or its scheduler took the machine back.
    TAKEN_BACK = "taken_back"
    MACHINE_SHUT_DOWN = "machine_shut_down"
    MACHINE_RESTARTED = "machine_restarted"
    #: Its process ended with code 0, or an observer saw it go, and the run was never finished.
    PROCESS_EXITED = "process_exited"
    #: Its machine reports now and lists its process: the run cannot reach Probe.
    STILL_RUNNING = "still_running"
    #: The run and its machine stopped sending data together.
    MACHINE_QUIET_TOO = "machine_quiet_too"
    LEFT_GPU = "left_gpu"
    #: In a Kubernetes pod Probe cannot see.
    POD_UNSEEN = "pod_unseen"
    UNKNOWN = "unknown"


#: These prove that the run ended. The rest say what was seen, and the run may come back.
ENDED_SILENCE_REASONS = frozenset(
    {
        SilenceReason.MACHINE_RELEASED,
        SilenceReason.TAKEN_BACK,
        SilenceReason.MACHINE_SHUT_DOWN,
        SilenceReason.MACHINE_RESTARTED,
        SilenceReason.PROCESS_EXITED,
    }
)


#: The `reason` on the status event of a close for silence alone, whatever the evidence says later.
STALE_REASON = "stale"
#: On the status event of a reopening: the `silence_reason` the run had until then, null for a run that failed. The run
#: itself forgets it, and an older event says only how it was closed.
REOPENED_SILENCE_KEY = "reopened_silence_reason"


class NoticeSource(StrEnum):
    """The cloud whose metadata server gave the preemption notice."""

    GCP = "gcp"
    AWS = "aws"
    AZURE = "azure"


#: As a sentence names it: "Google Cloud took back its spot machine".
NOTICE_SOURCE_NAMES: Mapping[NoticeSource, str] = {
    NoticeSource.GCP: "Google Cloud",
    NoticeSource.AWS: "AWS",
    NoticeSource.AZURE: "Azure",
}

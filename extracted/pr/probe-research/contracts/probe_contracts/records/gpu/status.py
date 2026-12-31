"""Whether a GPU is in use, as its machine last reported: the stored word and the word people read.

Standard library only."""

from __future__ import annotations

from collections.abc import Mapping

from ...compat import StrEnum


class GpuStatus(StrEnum):
    """Whether a GPU is in use, by the machine's newest report. Worked out in `app/compute/gpu_cards.py`."""

    IN_USE = "in_use"
    #: It answers, and nothing runs on it that Probe can see.
    NO_WORKLOAD = "no_workload"
    #: It gives no reading, one slice of it does not, or its machine stopped reporting: nobody can say whether it is in use.
    NO_REPORT = "no_report"


GPU_STATUS_WORDS: Mapping[GpuStatus, str] = {
    GpuStatus.IN_USE: "In use",
    GpuStatus.NO_WORKLOAD: "No workload seen",
    GpuStatus.NO_REPORT: "No report",
}

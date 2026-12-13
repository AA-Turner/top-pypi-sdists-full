from enum import StrEnum


class CdnSwapGapProbeState(StrEnum):
    DONE = "done"
    NONE = "none"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)

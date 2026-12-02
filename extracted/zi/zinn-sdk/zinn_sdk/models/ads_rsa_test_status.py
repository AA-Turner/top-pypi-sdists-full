from enum import StrEnum


class AdsRsaTestStatus(StrEnum):
    DECIDED = "decided"
    DONE = "done"
    RUNNING = "running"
    STOPPED = "stopped"

    def __str__(self) -> str:
        return str(self.value)

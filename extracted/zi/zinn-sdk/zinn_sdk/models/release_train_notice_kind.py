from enum import StrEnum


class ReleaseTrainNoticeKind(StrEnum):
    FINISHED = "finished"
    STARTED = "started"
    STOPPED = "stopped"

    def __str__(self) -> str:
        return str(self.value)

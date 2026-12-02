from enum import StrEnum


class ReleaseTrainRunState(StrEnum):
    CANARY = "canary"
    FINISHED = "finished"
    PLANNED = "planned"
    ROLLING = "rolling"
    SOAKING = "soaking"
    STOPPED = "stopped"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class DeployStatus(StrEnum):
    BUILDING = "building"
    FAILED = "failed"
    IDLE = "idle"
    LIVE = "live"
    QUEUED = "queued"

    def __str__(self) -> str:
        return str(self.value)

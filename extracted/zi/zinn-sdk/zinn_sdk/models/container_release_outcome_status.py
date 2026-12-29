from enum import StrEnum


class ContainerReleaseOutcomeStatus(StrEnum):
    FAILED = "failed"
    LIVE = "live"
    PENDING = "pending"
    SUPERSEDED = "superseded"

    def __str__(self) -> str:
        return str(self.value)

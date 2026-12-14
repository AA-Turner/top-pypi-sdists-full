from enum import StrEnum


class ContainerReleaseStatus(StrEnum):
    FAILED = "failed"
    LIVE = "live"
    PENDING = "pending"
    SUPERSEDED = "superseded"

    def __str__(self) -> str:
        return str(self.value)

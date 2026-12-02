from enum import StrEnum


class ArchiveSnapshotIndexState(StrEnum):
    ERROR = "error"
    PENDING = "pending"
    READY = "ready"
    STALE = "stale"

    def __str__(self) -> str:
        return str(self.value)

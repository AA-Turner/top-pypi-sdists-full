from enum import StrEnum


class SiteRepoSyncRunState(StrEnum):
    ADOPT = "adopt"
    CONFLICT = "conflict"
    ERROR = "error"
    IDLE = "idle"
    SYNCED = "synced"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)

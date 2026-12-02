from enum import StrEnum


class AdminCdnSpendEventKind(StrEnum):
    ERROR = "error"
    FALLBACK = "fallback"
    OVERAGE = "overage"
    PAUSE = "pause"
    RESTORE = "restore"
    RESUME = "resume"
    UPGRADE = "upgrade"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class SiteCdnUsageStatus(StrEnum):
    FAILED = "failed"
    FALLBACK = "fallback"
    OK = "ok"
    PAUSED = "paused"
    UNMETERED = "unmetered"
    WARNED = "warned"

    def __str__(self) -> str:
        return str(self.value)

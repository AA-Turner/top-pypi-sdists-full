from enum import StrEnum


class AdminCdnSpendSiteStatus(StrEnum):
    FAILED = "failed"
    FALLBACK = "fallback"
    OK = "ok"
    PAUSED = "paused"
    WARNED = "warned"

    def __str__(self) -> str:
        return str(self.value)

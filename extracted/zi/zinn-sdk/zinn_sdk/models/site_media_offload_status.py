from enum import StrEnum


class SiteMediaOffloadStatus(StrEnum):
    ACTIVE = "active"
    AWAITING_PAIRING = "awaiting_pairing"
    PAUSED = "paused"
    REVOKED = "revoked"

    def __str__(self) -> str:
        return str(self.value)

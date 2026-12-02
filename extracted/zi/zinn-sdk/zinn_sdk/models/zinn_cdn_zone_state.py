from enum import StrEnum


class ZinnCdnZoneState(StrEnum):
    ACTIVE = "active"
    OFF = "off"
    PAUSED_CREDIT = "paused_credit"
    PAUSED_STANDING = "paused_standing"
    REMOVED = "removed"

    def __str__(self) -> str:
        return str(self.value)

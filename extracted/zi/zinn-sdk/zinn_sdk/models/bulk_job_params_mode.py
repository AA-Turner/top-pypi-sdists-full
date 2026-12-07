from enum import StrEnum


class BulkJobParamsMode(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"
    COMING_SOON = "coming_soon"
    LIVE = "live"
    MAINTENANCE = "maintenance"
    OFF = "off"

    def __str__(self) -> str:
        return str(self.value)

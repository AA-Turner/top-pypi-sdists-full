from enum import StrEnum


class EmailMarketingWhatsappHealthState(StrEnum):
    BLOCKED = "blocked"
    LIMITED = "limited"
    NOT_CONNECTED = "not_connected"
    READY = "ready"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)

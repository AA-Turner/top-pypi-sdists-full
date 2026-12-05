from enum import StrEnum


class DnsRecordLiveState(StrEnum):
    LIVE = "live"
    SPREADING = "spreading"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)

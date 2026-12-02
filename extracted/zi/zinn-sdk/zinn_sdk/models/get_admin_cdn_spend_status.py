from enum import StrEnum


class GetAdminCdnSpendStatus(StrEnum):
    FAILED = "failed"
    OK = "ok"
    PAUSED = "paused"
    WARNED = "warned"

    def __str__(self) -> str:
        return str(self.value)

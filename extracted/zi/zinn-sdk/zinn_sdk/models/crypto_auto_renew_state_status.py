from enum import StrEnum


class CryptoAutoRenewStateStatus(StrEnum):
    ACTIVE = "active"
    OFF = "off"
    SCHEDULED = "scheduled"

    def __str__(self) -> str:
        return str(self.value)

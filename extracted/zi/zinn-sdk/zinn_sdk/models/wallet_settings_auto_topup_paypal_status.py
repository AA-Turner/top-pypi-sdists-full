from enum import StrEnum


class WalletSettingsAutoTopupPaypalStatus(StrEnum):
    ACTIVE = "active"
    APPROVAL_PENDING = "approval_pending"
    SUSPENDED = "suspended"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

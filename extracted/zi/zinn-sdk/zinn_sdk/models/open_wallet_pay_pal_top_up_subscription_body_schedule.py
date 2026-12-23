from enum import StrEnum


class OpenWalletPayPalTopUpSubscriptionBodySchedule(StrEnum):
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)

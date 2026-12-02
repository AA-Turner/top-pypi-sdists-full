from enum import StrEnum


class WalletSettingsUpdateAutoTopupSchedule(StrEnum):
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    VALUE_0 = ""
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)

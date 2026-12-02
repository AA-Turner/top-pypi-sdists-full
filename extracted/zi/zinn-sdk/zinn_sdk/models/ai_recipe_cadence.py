from enum import StrEnum


class AiRecipeCadence(StrEnum):
    DAILY = "daily"
    MANUAL = "manual"
    MONTHLY = "monthly"
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)

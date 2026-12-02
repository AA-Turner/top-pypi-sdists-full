from enum import StrEnum


class AiRecipeWriteCadence(StrEnum):
    DAILY = "daily"
    MANUAL = "manual"
    MONTHLY = "monthly"
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class AdsSavedViewCadence(StrEnum):
    DAILY = "daily"
    MONTHLY = "monthly"
    VALUE_0 = ""
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)

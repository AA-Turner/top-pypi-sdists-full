from enum import StrEnum


class ContentRunScheduleQuoteFunding(StrEnum):
    CREDITS = "credits"
    OWN_KEY = "own_key"

    def __str__(self) -> str:
        return str(self.value)

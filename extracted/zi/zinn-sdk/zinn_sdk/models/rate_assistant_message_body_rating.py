from enum import StrEnum


class RateAssistantMessageBodyRating(StrEnum):
    DOWN = "down"
    UP = "up"

    def __str__(self) -> str:
        return str(self.value)

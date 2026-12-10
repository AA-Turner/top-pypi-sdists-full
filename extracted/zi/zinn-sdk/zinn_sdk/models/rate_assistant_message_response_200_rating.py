from enum import StrEnum


class RateAssistantMessageResponse200Rating(StrEnum):
    DOWN = "down"
    UP = "up"

    def __str__(self) -> str:
        return str(self.value)

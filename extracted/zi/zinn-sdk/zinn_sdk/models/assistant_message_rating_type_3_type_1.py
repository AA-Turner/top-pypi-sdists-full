from enum import StrEnum


class AssistantMessageRatingType3Type1(StrEnum):
    DOWN = "down"
    UP = "up"

    def __str__(self) -> str:
        return str(self.value)

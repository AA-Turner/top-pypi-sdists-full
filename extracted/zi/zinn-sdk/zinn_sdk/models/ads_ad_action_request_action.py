from enum import StrEnum


class AdsAdActionRequestAction(StrEnum):
    DELETE = "delete"
    PAUSE = "pause"
    UNPAUSE = "unpause"

    def __str__(self) -> str:
        return str(self.value)

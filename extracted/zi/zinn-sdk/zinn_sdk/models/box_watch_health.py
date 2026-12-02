from enum import StrEnum


class BoxWatchHealth(StrEnum):
    DOWN = "down"
    SUSPECT = "suspect"
    UP = "up"

    def __str__(self) -> str:
        return str(self.value)

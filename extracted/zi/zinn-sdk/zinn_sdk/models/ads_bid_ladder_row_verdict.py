from enum import StrEnum


class AdsBidLadderRowVerdict(StrEnum):
    DOWN = "down"
    KEPT = "kept"
    LEARNING = "learning"
    NOT_YET = "not_yet"
    TOP = "top"
    UP = "up"

    def __str__(self) -> str:
        return str(self.value)

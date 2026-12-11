from enum import StrEnum


class SeoBoughtLinkState(StrEnum):
    LIVE = "live"
    LOST = "lost"
    ORDERED = "ordered"

    def __str__(self) -> str:
        return str(self.value)

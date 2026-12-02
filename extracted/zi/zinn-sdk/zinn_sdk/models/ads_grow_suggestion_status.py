from enum import StrEnum


class AdsGrowSuggestionStatus(StrEnum):
    DISMISSED = "dismissed"
    DONE = "done"
    OPEN = "open"
    SUPERSEDED = "superseded"

    def __str__(self) -> str:
        return str(self.value)

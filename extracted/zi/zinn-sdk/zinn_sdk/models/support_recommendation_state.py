from enum import StrEnum


class SupportRecommendationState(StrEnum):
    ACTED = "acted"
    DISMISSED = "dismissed"
    IGNORED = "ignored"
    OPEN = "open"
    SUPERSEDED = "superseded"

    def __str__(self) -> str:
        return str(self.value)

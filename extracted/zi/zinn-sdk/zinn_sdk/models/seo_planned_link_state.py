from enum import StrEnum


class SeoPlannedLinkState(StrEnum):
    LIVE = "live"
    LOST = "lost"
    ORDERED = "ordered"
    PLANNED = "planned"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)

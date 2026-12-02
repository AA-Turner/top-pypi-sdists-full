from enum import StrEnum


class SiteCleanupBoardDeletionsRowsItemReason(StrEnum):
    ABANDONED = "abandoned"
    DUNNING = "dunning"

    def __str__(self) -> str:
        return str(self.value)

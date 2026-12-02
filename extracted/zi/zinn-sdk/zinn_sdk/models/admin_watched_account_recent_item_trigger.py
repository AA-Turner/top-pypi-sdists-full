from enum import StrEnum


class AdminWatchedAccountRecentItemTrigger(StrEnum):
    PUBLISH = "publish"
    RESCAN = "rescan"

    def __str__(self) -> str:
        return str(self.value)

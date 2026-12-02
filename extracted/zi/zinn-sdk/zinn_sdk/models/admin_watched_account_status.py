from enum import StrEnum


class AdminWatchedAccountStatus(StrEnum):
    ENDED = "ended"
    WATCHING = "watching"

    def __str__(self) -> str:
        return str(self.value)

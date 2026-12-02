from enum import StrEnum


class ListAdminWatchedAccountsStatus(StrEnum):
    ENDED = "ended"
    WATCHING = "watching"

    def __str__(self) -> str:
        return str(self.value)

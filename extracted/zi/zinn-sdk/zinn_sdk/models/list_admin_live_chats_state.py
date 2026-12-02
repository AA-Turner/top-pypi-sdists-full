from enum import StrEnum


class ListAdminLiveChatsState(StrEnum):
    CLOSED = "closed"
    LIVE = "live"
    TICKET = "ticket"

    def __str__(self) -> str:
        return str(self.value)

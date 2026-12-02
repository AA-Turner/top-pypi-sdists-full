from enum import StrEnum


class ListQuoteRequestsStatus(StrEnum):
    ALL = "all"
    CLOSED = "closed"
    LOST = "lost"
    NEW = "new"
    OPEN = "open"
    QUOTED = "quoted"
    WON = "won"

    def __str__(self) -> str:
        return str(self.value)

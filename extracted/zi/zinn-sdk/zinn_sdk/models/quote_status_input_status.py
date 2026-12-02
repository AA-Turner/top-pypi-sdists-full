from enum import StrEnum


class QuoteStatusInputStatus(StrEnum):
    CLOSED = "closed"
    LOST = "lost"
    NEW = "new"
    QUOTED = "quoted"
    WON = "won"

    def __str__(self) -> str:
        return str(self.value)

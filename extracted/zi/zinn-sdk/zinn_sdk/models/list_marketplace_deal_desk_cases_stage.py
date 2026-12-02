from enum import StrEnum


class ListMarketplaceDealDeskCasesStage(StrEnum):
    CLOSED = "closed"
    CLOSING = "closing"
    CONTACTED = "contacted"
    DUE_DILIGENCE = "due_diligence"
    LOST = "lost"
    NEGOTIATING = "negotiating"
    NEW = "new"
    OPEN = "open"
    WON = "won"

    def __str__(self) -> str:
        return str(self.value)

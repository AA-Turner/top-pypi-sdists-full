from enum import StrEnum


class UpdateMarketplaceDealDeskCaseBodyStage(StrEnum):
    CLOSING = "closing"
    CONTACTED = "contacted"
    DUE_DILIGENCE = "due_diligence"
    LOST = "lost"
    NEGOTIATING = "negotiating"
    NEW = "new"
    WON = "won"

    def __str__(self) -> str:
        return str(self.value)

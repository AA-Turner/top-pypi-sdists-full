from enum import StrEnum


class AdsBudgetFlagState(StrEnum):
    CEILING = "ceiling"
    FLAGGED = "flagged"
    HELD = "held"
    QUALITY = "quality"
    RAISED = "raised"
    RECENT = "recent"
    SUGGESTED = "suggested"

    def __str__(self) -> str:
        return str(self.value)

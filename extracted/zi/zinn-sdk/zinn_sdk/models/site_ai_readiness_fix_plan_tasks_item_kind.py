from enum import StrEnum


class SiteAiReadinessFixPlanTasksItemKind(StrEnum):
    CANNOT_FIX = "cannot_fix"
    CHANGE = "change"
    FREE = "free"

    def __str__(self) -> str:
        return str(self.value)

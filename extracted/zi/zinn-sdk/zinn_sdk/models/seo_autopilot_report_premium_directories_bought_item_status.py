from enum import StrEnum


class SeoAutopilotReportPremiumDirectoriesBoughtItemStatus(StrEnum):
    IN_PROGRESS = "in_progress"
    LISTED = "listed"

    def __str__(self) -> str:
        return str(self.value)

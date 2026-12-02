from enum import StrEnum


class ListAdminSurveyResponsesExport(StrEnum):
    CSV = "csv"

    def __str__(self) -> str:
        return str(self.value)

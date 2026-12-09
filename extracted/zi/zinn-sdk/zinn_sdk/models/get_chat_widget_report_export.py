from enum import StrEnum


class GetChatWidgetReportExport(StrEnum):
    CSV = "csv"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class ClientReportSinkKind(StrEnum):
    GOOGLE_DRIVE = "google_drive"
    GOOGLE_SHEETS = "google_sheets"

    def __str__(self) -> str:
        return str(self.value)

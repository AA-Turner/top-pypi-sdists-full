from enum import StrEnum


class CdnSettingsCarryReportTarget(StrEnum):
    DESTINATION = "destination"
    SOURCE = "source"

    def __str__(self) -> str:
        return str(self.value)

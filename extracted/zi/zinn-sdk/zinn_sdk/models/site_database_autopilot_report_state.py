from enum import StrEnum


class SiteDatabaseAutopilotReportState(StrEnum):
    OK = "ok"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)

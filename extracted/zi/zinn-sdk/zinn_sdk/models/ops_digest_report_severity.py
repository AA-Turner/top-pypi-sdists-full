from enum import StrEnum


class OpsDigestReportSeverity(StrEnum):
    CRIT = "crit"
    OK = "ok"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)

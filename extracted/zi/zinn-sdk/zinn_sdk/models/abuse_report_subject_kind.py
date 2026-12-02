from enum import StrEnum


class AbuseReportSubjectKind(StrEnum):
    SERVER = "server"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)

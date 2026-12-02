from enum import StrEnum


class SiteWordPressSiteHealthTestStatus(StrEnum):
    CRITICAL = "critical"
    GOOD = "good"
    RECOMMENDED = "recommended"

    def __str__(self) -> str:
        return str(self.value)

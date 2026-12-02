from enum import StrEnum


class SiteServiceRestartOutcomeResult(StrEnum):
    FAILED = "failed"
    RECOVERED = "recovered"
    STILLDOWN = "stillDown"
    SUPPRESSED = "suppressed"

    def __str__(self) -> str:
        return str(self.value)

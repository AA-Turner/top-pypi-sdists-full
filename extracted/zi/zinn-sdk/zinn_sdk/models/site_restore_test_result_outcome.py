from enum import StrEnum


class SiteRestoreTestResultOutcome(StrEnum):
    FAILED = "failed"
    PASSED = "passed"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)

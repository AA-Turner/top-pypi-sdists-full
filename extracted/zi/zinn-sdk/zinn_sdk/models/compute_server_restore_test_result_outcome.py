from enum import StrEnum


class ComputeServerRestoreTestResultOutcome(StrEnum):
    FAILED = "failed"
    PASSED = "passed"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)

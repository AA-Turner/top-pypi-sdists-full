from enum import StrEnum


class ProviderAccountBulkResultEntryOutcome(StrEnum):
    CREATED = "created"
    FAILED = "failed"
    SKIPPED = "skipped"
    VALIDATED = "validated"

    def __str__(self) -> str:
        return str(self.value)

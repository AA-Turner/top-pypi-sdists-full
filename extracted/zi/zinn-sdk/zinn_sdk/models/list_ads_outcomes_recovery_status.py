from enum import StrEnum


class ListAdsOutcomesRecoveryStatus(StrEnum):
    FAILED = "failed"
    PENDING = "pending"
    SKIPPED = "skipped"
    UPLOADED = "uploaded"

    def __str__(self) -> str:
        return str(self.value)

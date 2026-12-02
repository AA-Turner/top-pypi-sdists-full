from enum import StrEnum


class SiteImportStatus(StrEnum):
    BUILDING = "building"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    DEPLOYING = "deploying"
    FAILED = "failed"
    FETCHING = "fetching"
    INDEXING = "indexing"
    PENDING = "pending"
    VERIFYING = "verifying"

    def __str__(self) -> str:
        return str(self.value)

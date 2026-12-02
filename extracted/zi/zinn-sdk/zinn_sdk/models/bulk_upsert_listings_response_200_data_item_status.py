from enum import StrEnum


class BulkUpsertListingsResponse200DataItemStatus(StrEnum):
    CREATED = "created"
    ERROR = "error"
    UPDATED = "updated"

    def __str__(self) -> str:
        return str(self.value)

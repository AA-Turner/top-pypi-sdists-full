from enum import StrEnum


class ComputeBulkPowerResultRefusedItemCode(StrEnum):
    NOT_FOUND = "not_found"
    REFUSED = "refused"

    def __str__(self) -> str:
        return str(self.value)

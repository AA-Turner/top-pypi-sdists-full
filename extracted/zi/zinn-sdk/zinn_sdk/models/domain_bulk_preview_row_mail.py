from enum import StrEnum


class DomainBulkPreviewRowMail(StrEnum):
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)

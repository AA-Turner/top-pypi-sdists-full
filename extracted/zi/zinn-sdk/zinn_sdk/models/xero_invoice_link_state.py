from enum import StrEnum


class XeroInvoiceLinkState(StrEnum):
    FAILED = "failed"
    PENDING = "pending"
    SKIPPED = "skipped"
    SYNCED = "synced"

    def __str__(self) -> str:
        return str(self.value)

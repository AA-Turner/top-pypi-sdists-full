from enum import StrEnum


class MailboxImportStatus(StrEnum):
    CANCELLED = "cancelled"
    FAILED = "failed"
    FINISHED = "finished"
    PENDING = "pending"
    SYNCED = "synced"
    SYNCING = "syncing"

    def __str__(self) -> str:
        return str(self.value)

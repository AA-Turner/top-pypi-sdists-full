from enum import StrEnum


class ApplyInboxActionBodyAction(StrEnum):
    ARCHIVE = "archive"
    ARCHIVE_READ = "archive_read"
    DELETE = "delete"
    UNARCHIVE = "unarchive"
    UNDO = "undo"

    def __str__(self) -> str:
        return str(self.value)

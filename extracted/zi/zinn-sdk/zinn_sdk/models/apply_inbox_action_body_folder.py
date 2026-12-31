from enum import StrEnum


class ApplyInboxActionBodyFolder(StrEnum):
    ARCHIVE = "archive"
    INBOX = "inbox"

    def __str__(self) -> str:
        return str(self.value)

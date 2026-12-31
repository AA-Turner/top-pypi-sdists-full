from enum import StrEnum


class GetInboxThreadFolder(StrEnum):
    ARCHIVE = "archive"
    INBOX = "inbox"

    def __str__(self) -> str:
        return str(self.value)

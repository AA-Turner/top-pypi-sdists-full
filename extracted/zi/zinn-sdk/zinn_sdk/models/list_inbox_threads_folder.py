from enum import StrEnum


class ListInboxThreadsFolder(StrEnum):
    ARCHIVE = "archive"
    INBOX = "inbox"

    def __str__(self) -> str:
        return str(self.value)

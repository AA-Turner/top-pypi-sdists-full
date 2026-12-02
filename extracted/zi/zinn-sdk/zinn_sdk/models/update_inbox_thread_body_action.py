from enum import StrEnum


class UpdateInboxThreadBodyAction(StrEnum):
    ARCHIVE = "archive"
    READ = "read"

    def __str__(self) -> str:
        return str(self.value)

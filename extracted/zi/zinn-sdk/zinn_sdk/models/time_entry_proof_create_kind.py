from enum import StrEnum


class TimeEntryProofCreateKind(StrEnum):
    CODE = "code"
    DOCUMENT = "document"
    LINK = "link"
    SCREENSHOT = "screenshot"
    VIDEO = "video"

    def __str__(self) -> str:
        return str(self.value)

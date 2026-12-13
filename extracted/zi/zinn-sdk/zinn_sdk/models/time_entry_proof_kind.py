from enum import StrEnum


class TimeEntryProofKind(StrEnum):
    CODE = "code"
    DOCUMENT = "document"
    LINK = "link"
    SCREENSHOT = "screenshot"
    VIDEO = "video"

    def __str__(self) -> str:
        return str(self.value)

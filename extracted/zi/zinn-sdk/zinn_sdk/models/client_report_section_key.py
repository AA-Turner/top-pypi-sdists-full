from enum import StrEnum


class ClientReportSectionKey(StrEnum):
    AI_VISIBILITY = "ai_visibility"
    AUTHORITY = "authority"
    BACKLINKS = "backlinks"
    INDEX = "index"
    MENTIONS = "mentions"
    ONPAGE = "onpage"
    RANK = "rank"
    WORK = "work"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class AdsHistoryImportStatus(StrEnum):
    DONE = "done"
    FAILED = "failed"
    QUEUED = "queued"
    READING = "reading"

    def __str__(self) -> str:
        return str(self.value)

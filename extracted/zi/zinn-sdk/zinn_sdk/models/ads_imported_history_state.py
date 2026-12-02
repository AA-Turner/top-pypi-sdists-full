from enum import StrEnum


class AdsImportedHistoryState(StrEnum):
    DONE = "done"
    PAUSED = "paused"
    READING = "reading"

    def __str__(self) -> str:
        return str(self.value)

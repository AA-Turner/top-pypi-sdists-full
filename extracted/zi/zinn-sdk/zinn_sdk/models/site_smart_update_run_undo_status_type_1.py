from enum import StrEnum


class SiteSmartUpdateRunUndoStatusType1(StrEnum):
    DONE = "done"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)

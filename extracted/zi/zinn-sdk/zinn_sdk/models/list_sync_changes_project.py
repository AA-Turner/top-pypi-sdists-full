from enum import StrEnum


class ListSyncChangesProject(StrEnum):
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

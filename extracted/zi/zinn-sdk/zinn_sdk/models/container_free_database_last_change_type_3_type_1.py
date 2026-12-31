from enum import StrEnum


class ContainerFreeDatabaseLastChangeType3Type1(StrEnum):
    DONE = "done"
    FAILED = "failed"

    def __str__(self) -> str:
        return str(self.value)

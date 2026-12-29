from enum import StrEnum


class ContainerLogsPartType3Type1(StrEnum):
    FAILED = "failed"
    LAST = "last"
    START = "start"

    def __str__(self) -> str:
        return str(self.value)

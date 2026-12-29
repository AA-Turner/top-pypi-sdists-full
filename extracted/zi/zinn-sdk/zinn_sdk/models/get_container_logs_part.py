from enum import StrEnum


class GetContainerLogsPart(StrEnum):
    FAILED = "failed"
    LAST = "last"
    START = "start"

    def __str__(self) -> str:
        return str(self.value)

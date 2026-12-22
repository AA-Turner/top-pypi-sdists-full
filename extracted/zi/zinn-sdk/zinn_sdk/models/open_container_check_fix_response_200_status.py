from enum import StrEnum


class OpenContainerCheckFixResponse200Status(StrEnum):
    MANUAL = "manual"
    OPENED = "opened"
    UNCHANGED = "unchanged"

    def __str__(self) -> str:
        return str(self.value)

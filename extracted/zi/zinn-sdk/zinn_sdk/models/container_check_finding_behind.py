from enum import StrEnum


class ContainerCheckFindingBehind(StrEnum):
    MAJOR = "major"
    MINOR = "minor"

    def __str__(self) -> str:
        return str(self.value)

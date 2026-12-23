from enum import StrEnum


class ContainerCodeReportSource(StrEnum):
    BUILD = "build"
    IMAGE = "image"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)

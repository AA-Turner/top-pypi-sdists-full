from enum import StrEnum


class ContainerCodeReportSource(StrEnum):
    BUILD = "build"
    IMAGE = "image"

    def __str__(self) -> str:
        return str(self.value)

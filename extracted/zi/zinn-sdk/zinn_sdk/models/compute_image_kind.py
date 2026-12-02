from enum import StrEnum


class ComputeImageKind(StrEnum):
    APP = "app"
    OS = "os"

    def __str__(self) -> str:
        return str(self.value)

# Python internals
from enum import StrEnum


class LogIoStream(StrEnum):
    OTHER = "other"
    STDERR = "stderr"
    STDOUT = "stdout"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class ComputeImageOsFamily(StrEnum):
    VALUE_0 = ""
    WINDOWS = "windows"

    def __str__(self) -> str:
        return str(self.value)

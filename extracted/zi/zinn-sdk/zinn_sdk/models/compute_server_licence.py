from enum import StrEnum


class ComputeServerLicence(StrEnum):
    VALUE_0 = ""
    WINDOWS = "windows"

    def __str__(self) -> str:
        return str(self.value)

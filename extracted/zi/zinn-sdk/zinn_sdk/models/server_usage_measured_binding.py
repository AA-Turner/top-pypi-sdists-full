from enum import StrEnum


class ServerUsageMeasuredBinding(StrEnum):
    CPU = "cpu"
    DISK = "disk"
    RAM = "ram"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

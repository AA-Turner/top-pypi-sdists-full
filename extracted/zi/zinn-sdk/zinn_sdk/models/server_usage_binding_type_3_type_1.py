from enum import StrEnum


class ServerUsageBindingType3Type1(StrEnum):
    CPU = "cpu"
    DISK = "disk"
    RAM = "ram"

    def __str__(self) -> str:
        return str(self.value)

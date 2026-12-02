from enum import StrEnum


class BulkJobParamsMode(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"
    OFF = "off"

    def __str__(self) -> str:
        return str(self.value)

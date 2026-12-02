from enum import StrEnum


class CdnSslMode(StrEnum):
    FULL = "full"
    OFF = "off"
    STRICT = "strict"

    def __str__(self) -> str:
        return str(self.value)

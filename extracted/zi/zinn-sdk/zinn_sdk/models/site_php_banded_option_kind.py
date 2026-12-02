from enum import StrEnum


class SitePhpBandedOptionKind(StrEnum):
    BOOL = "bool"
    BYTES = "bytes"
    ENUM = "enum"
    INT = "int"
    SECONDS = "seconds"
    TEXT = "text"

    def __str__(self) -> str:
        return str(self.value)

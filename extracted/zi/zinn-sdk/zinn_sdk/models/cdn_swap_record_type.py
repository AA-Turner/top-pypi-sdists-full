from enum import StrEnum


class CdnSwapRecordType(StrEnum):
    CNAME = "CNAME"

    def __str__(self) -> str:
        return str(self.value)

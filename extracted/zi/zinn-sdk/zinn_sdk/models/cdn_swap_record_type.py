from enum import StrEnum


class CdnSwapRecordType(StrEnum):
    A = "A"
    AAAA = "AAAA"
    ALIAS = "ALIAS"
    CNAME = "CNAME"

    def __str__(self) -> str:
        return str(self.value)

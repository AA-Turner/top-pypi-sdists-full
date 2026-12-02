from enum import StrEnum


class SiteQuotaUnit(StrEnum):
    FILES = "files"
    GB = "GB"
    MB = "MB"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class SiteOriginHostRecordType(StrEnum):
    A = "A"

    def __str__(self) -> str:
        return str(self.value)

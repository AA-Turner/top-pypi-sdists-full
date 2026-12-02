from enum import StrEnum


class IncludedDomainReleaseSource(StrEnum):
    INCLUDED = "included"
    TRANSFER = "transfer"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class ListHostingRegionsInclude(StrEnum):
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)

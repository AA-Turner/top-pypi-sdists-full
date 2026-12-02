from enum import StrEnum


class SiteContentStateState(StrEnum):
    EMPTY = "empty"
    PRESENT = "present"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)

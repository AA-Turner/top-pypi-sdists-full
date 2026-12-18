from enum import StrEnum


class SeoDirectoryPackState(StrEnum):
    AWAITING_BRAND = "awaiting_brand"
    CLOSED = "closed"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)

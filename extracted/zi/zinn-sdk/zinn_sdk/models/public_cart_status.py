from enum import StrEnum


class PublicCartStatus(StrEnum):
    CONVERTED = "converted"
    EXPIRED = "expired"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)

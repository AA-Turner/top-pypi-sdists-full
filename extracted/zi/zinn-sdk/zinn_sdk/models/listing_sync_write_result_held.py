from enum import StrEnum


class ListingSyncWriteResultHeld(StrEnum):
    DUPLICATE_DOMAIN = "duplicate_domain"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

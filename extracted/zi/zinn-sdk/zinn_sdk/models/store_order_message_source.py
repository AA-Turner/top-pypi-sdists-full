from enum import StrEnum


class StoreOrderMessageSource(StrEnum):
    STAFF = "staff"
    STORE = "store"

    def __str__(self) -> str:
        return str(self.value)

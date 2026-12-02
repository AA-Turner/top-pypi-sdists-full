from enum import StrEnum


class VendorBalanceOrigin(StrEnum):
    CONNECTION = "connection"
    POOL = "pool"

    def __str__(self) -> str:
        return str(self.value)

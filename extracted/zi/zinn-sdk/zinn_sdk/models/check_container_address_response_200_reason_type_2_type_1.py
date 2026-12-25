from enum import StrEnum


class CheckContainerAddressResponse200ReasonType2Type1(StrEnum):
    BLOCKED = "blocked"
    BRAND = "brand"
    FORMAT = "format"
    RESERVED = "reserved"
    SAME = "same"
    TAKEN = "taken"

    def __str__(self) -> str:
        return str(self.value)

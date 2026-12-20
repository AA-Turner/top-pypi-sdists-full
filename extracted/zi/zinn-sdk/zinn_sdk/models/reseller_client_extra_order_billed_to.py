from enum import StrEnum


class ResellerClientExtraOrderBilledTo(StrEnum):
    CLIENT = "client"
    RESELLER = "reseller"

    def __str__(self) -> str:
        return str(self.value)

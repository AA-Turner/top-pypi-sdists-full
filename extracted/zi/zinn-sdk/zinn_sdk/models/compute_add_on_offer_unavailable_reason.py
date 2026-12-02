from enum import StrEnum


class ComputeAddOnOfferUnavailableReason(StrEnum):
    OUT_OF_STOCK = "out_of_stock"
    UNSTOCKED = "unstocked"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

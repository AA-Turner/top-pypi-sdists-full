from enum import StrEnum


class ExtraVendorCostLadder(StrEnum):
    GRACE = "grace"
    INSTANT = "instant"

    def __str__(self) -> str:
        return str(self.value)

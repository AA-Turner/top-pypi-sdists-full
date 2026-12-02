from enum import StrEnum


class ComputeServerBillingHold(StrEnum):
    FUNDS = "funds"
    SPEND_CAP = "spend_cap"
    STANDING = "standing"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

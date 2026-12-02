from enum import StrEnum


class ComputeServerRenewalPriceInterval(StrEnum):
    ANNUAL = "annual"
    MONTHLY = "monthly"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)

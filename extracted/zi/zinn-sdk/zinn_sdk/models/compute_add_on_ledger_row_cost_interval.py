from enum import StrEnum


class ComputeAddOnLedgerRowCostInterval(StrEnum):
    ANNUAL = "annual"
    MONTHLY = "monthly"

    def __str__(self) -> str:
        return str(self.value)

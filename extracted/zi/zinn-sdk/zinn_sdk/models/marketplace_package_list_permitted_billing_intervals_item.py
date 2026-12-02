from enum import StrEnum


class MarketplacePackageListPermittedBillingIntervalsItem(StrEnum):
    ANNUAL = "annual"
    MONTHLY = "monthly"

    def __str__(self) -> str:
        return str(self.value)

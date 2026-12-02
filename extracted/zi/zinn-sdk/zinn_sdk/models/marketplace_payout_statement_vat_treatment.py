from enum import StrEnum


class MarketplacePayoutStatementVatTreatment(StrEnum):
    NOT_REGISTERED = "not_registered"
    REGISTERED_DOMESTIC = "registered_domestic"
    REGISTERED_REVERSE_CHARGE = "registered_reverse_charge"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)

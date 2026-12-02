from enum import StrEnum


class MarketplaceGuaranteeTerm(StrEnum):
    LIFETIME = "lifetime"
    PAID_PERIOD = "paid_period"
    SIX_MONTHS = "six_months"
    THREE_MONTHS = "three_months"
    TWELVE_MONTHS = "twelve_months"
    TWENTYFOUR_MONTHS = "twentyfour_months"

    def __str__(self) -> str:
        return str(self.value)

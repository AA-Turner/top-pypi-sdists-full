from enum import StrEnum


class GuestPostSiteHeldHoldReason(StrEnum):
    MAJOR_SITE_LOW_PRICE = "major_site_low_price"
    TOP_DR_LOW_PRICE = "top_dr_low_price"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

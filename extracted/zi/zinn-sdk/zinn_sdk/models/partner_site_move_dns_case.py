from enum import StrEnum


class PartnerSiteMoveDnsCase(StrEnum):
    CUSTOMER_SWITCH = "customer_switch"
    PARTNER_SWITCH = "partner_switch"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)

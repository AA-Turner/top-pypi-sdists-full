from enum import StrEnum


class EmailMarketingUsRegistrationReasonCode(StrEnum):
    BRAND_IDENTITY = "brand_identity"
    CAMPAIGN_REJECTED = "campaign_rejected"
    CARRIER_REJECTED = "carrier_rejected"
    DETAILS_INVALID = "details_invalid"
    RENEWAL_UNPAID = "renewal_unpaid"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)

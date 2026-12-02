from enum import StrEnum


class AdsTrackingHubServerSendsAdditionalPropertyLastErrorType0Class(StrEnum):
    CREDENTIAL_INVALID = "credential_invalid"
    ENTITLEMENT_EXHAUSTED = "entitlement_exhausted"
    PERMANENT = "permanent"
    PROVIDER_BILLING = "provider_billing"
    PROVIDER_OUTAGE = "provider_outage"
    RATE_LIMITED = "rate_limited"
    TARGET_UNREACHABLE = "target_unreachable"

    def __str__(self) -> str:
        return str(self.value)

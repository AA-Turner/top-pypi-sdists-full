from enum import StrEnum


class MarketplacePayoutReadinessReasonsItem(StrEnum):
    COUNTRY_DETAILS_INCOMPLETE = "country_details_incomplete"
    DAC7_DATA_INCOMPLETE = "dac7_data_incomplete"
    DESTINATION_COOLING_OFF = "destination_cooling_off"
    DOCUMENT_EXPIRED = "document_expired"
    DOCUMENT_MISSING = "document_missing"
    DOCUMENT_REQUEST_HOLDS_PAYOUTS = "document_request_holds_payouts"
    IDENTITY_UNVERIFIED = "identity_unverified"
    NO_DESTINATION = "no_destination"
    NO_VERIFICATION = "no_verification"
    PAYOUT_METHOD_RETIRED = "payout_method_retired"
    SANCTIONS_NOT_CLEAR = "sanctions_not_clear"
    SANCTIONS_NOT_SCREENED = "sanctions_not_screened"
    SUBJECT_NOT_APPROVED = "subject_not_approved"
    VENDOR_NOT_APPROVED = "vendor_not_approved"
    VERIFICATION_NOT_APPROVED = "verification_not_approved"

    def __str__(self) -> str:
        return str(self.value)

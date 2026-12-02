from enum import StrEnum


class WalletUpcomingChargesChargesItemKind(StrEnum):
    ADS_TRACKING_NUMBER = "ads_tracking_number"
    SMS_US_REGISTRATION = "sms_us_registration"
    SUBSCRIPTION_RENEWAL = "subscription_renewal"

    def __str__(self) -> str:
        return str(self.value)

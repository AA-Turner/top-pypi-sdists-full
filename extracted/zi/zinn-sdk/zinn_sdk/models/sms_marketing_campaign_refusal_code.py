from enum import StrEnum


class SmsMarketingCampaignRefusalCode(StrEnum):
    ACCOUNT_ON_HOLD = "account_on_hold"
    CHANNEL_OFF = "channel_off"
    EMPTY = "empty"
    INCOMPLETE = "incomplete"
    NOT_CONFIGURED = "not_configured"
    NOT_OPEN = "not_open"
    NO_CREDIT = "no_credit"
    OWN_SENDER_REQUIRED = "own_sender_required"
    PAUSED = "paused"
    REVIEW = "review"
    TOO_LONG = "too_long"
    WHATSAPP_NOT_READY = "whatsapp_not_ready"

    def __str__(self) -> str:
        return str(self.value)

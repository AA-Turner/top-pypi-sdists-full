from enum import StrEnum


class ReceiveAdsCheckoutWebhookResponse200Action(StrEnum):
    IGNORED = "ignored"
    OTHERMODE = "otherMode"
    RECEIVED = "received"

    def __str__(self) -> str:
        return str(self.value)

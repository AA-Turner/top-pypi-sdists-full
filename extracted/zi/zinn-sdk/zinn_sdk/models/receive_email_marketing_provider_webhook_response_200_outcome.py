from enum import StrEnum


class ReceiveEmailMarketingProviderWebhookResponse200Outcome(StrEnum):
    DUPLICATE = "duplicate"
    IGNORED = "ignored"
    RECORDED = "recorded"
    SUBSCRIBED = "subscribed"

    def __str__(self) -> str:
        return str(self.value)

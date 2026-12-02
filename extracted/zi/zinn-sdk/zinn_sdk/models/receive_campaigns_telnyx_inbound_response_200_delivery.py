from enum import StrEnum


class ReceiveCampaignsTelnyxInboundResponse200Delivery(StrEnum):
    DELIVERED = "delivered"
    FAILED = "failed"
    UNCONFIRMED = "unconfirmed"

    def __str__(self) -> str:
        return str(self.value)

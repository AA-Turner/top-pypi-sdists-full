from enum import StrEnum


class EmailMarketingMessageDelivery(StrEnum):
    DELIVERED = "delivered"
    FAILED = "failed"
    UNCONFIRMED = "unconfirmed"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

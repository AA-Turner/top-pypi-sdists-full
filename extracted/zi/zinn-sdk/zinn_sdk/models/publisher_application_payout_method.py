from enum import StrEnum


class PublisherApplicationPayoutMethod(StrEnum):
    BANK = "bank"
    CREDIT = "credit"
    PAYPAL = "paypal"

    def __str__(self) -> str:
        return str(self.value)

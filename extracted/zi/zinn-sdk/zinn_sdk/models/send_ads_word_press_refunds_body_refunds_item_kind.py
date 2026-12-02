from enum import StrEnum


class SendAdsWordPressRefundsBodyRefundsItemKind(StrEnum):
    PURCHASE = "purchase"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)

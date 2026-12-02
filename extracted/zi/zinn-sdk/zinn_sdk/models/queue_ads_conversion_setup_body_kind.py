from enum import StrEnum


class QueueAdsConversionSetupBodyKind(StrEnum):
    LEAD = "lead"
    PURCHASE = "purchase"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class EmailMarketingColdWarmupSpamByProviderItemProvider(StrEnum):
    GMAIL = "gmail"
    MICROSOFT = "microsoft"
    OTHER = "other"

    def __str__(self) -> str:
        return str(self.value)

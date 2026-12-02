from enum import StrEnum


class ConversionsReportDimension(StrEnum):
    CAMPAIGN = "campaign"
    CHANNEL = "channel"
    KIND = "kind"
    MEDIUM = "medium"
    PRODUCT = "product"
    SITE = "site"
    SOURCE = "source"

    def __str__(self) -> str:
        return str(self.value)

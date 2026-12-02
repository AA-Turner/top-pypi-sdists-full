from enum import StrEnum


class EmailMarketingSenderListManagedLocationsItemProvider(StrEnum):
    SES = "ses"
    TELNYX = "telnyx"

    def __str__(self) -> str:
        return str(self.value)

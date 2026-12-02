from enum import StrEnum


class EmailMarketingSenderManagedType0Provider(StrEnum):
    SES = "ses"
    TELNYX = "telnyx"

    def __str__(self) -> str:
        return str(self.value)

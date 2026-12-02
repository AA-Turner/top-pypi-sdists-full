from enum import StrEnum


class EmailMarketingFormSubmitResponse202Status(StrEnum):
    CHECK_YOUR_INBOX = "check_your_inbox"

    def __str__(self) -> str:
        return str(self.value)

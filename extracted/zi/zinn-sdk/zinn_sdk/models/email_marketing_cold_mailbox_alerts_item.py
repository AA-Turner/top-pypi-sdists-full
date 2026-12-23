from enum import StrEnum


class EmailMarketingColdMailboxAlertsItem(StrEnum):
    BLOCKLIST = "blocklist"
    BOUNCES = "bounces"
    SPAM = "spam"

    def __str__(self) -> str:
        return str(self.value)

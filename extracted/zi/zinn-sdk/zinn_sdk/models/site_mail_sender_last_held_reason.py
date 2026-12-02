from enum import StrEnum


class SiteMailSenderLastHeldReason(StrEnum):
    DAY_CAP = "day_cap"
    SPAM = "spam"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

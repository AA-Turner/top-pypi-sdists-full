from enum import StrEnum


class ConversionsReportRecentItemAttribution(StrEnum):
    CLICK = "click"
    NONE = "none"
    PURCHASE = "purchase"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)

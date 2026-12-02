from enum import StrEnum


class ConversionsReportRecentItemKind(StrEnum):
    CANCEL = "cancel"
    INSTALL = "install"
    PURCHASE = "purchase"
    REFUND = "refund"
    RENEWAL = "renewal"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)

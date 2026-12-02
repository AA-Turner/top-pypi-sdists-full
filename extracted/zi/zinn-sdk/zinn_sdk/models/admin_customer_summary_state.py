from enum import StrEnum


class AdminCustomerSummaryState(StrEnum):
    CLOSED = "closed"
    LAPSED = "lapsed"
    NEVER_BOUGHT = "never_bought"
    OVERDUE = "overdue"
    PAYING = "paying"
    SUSPENDED = "suspended"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)

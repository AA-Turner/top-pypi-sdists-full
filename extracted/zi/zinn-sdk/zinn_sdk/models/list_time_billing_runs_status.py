from enum import StrEnum


class ListTimeBillingRunsStatus(StrEnum):
    CLAIMED = "claimed"
    FAILED = "failed"
    INVOICED = "invoiced"
    RELEASED = "released"

    def __str__(self) -> str:
        return str(self.value)

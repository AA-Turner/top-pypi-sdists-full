from enum import StrEnum


class MySeoEngagementPeriodsItemStatus(StrEnum):
    PAID = "paid"
    UNPAID = "unpaid"

    def __str__(self) -> str:
        return str(self.value)

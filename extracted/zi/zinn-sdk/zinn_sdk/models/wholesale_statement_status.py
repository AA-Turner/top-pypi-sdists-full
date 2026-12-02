from enum import StrEnum


class WholesaleStatementStatus(StrEnum):
    ISSUED = "issued"
    NEEDS_REVIEW = "needs_review"
    OPEN = "open"
    PAID = "paid"

    def __str__(self) -> str:
        return str(self.value)

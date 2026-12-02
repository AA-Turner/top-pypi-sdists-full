from enum import StrEnum


class SubscriptionPaymentOutcomeOutcome(StrEnum):
    DEBT_PAID = "debt_paid"
    EXTENDED = "extended"
    NOT_MOVED = "not_moved"
    STILL_LAPSED = "still_lapsed"

    def __str__(self) -> str:
        return str(self.value)

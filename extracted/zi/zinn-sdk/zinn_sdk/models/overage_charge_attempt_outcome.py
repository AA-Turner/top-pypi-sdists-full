from enum import StrEnum


class OverageChargeAttemptOutcome(StrEnum):
    ACTION_REQUIRED = "action_required"
    DECLINED = "declined"
    NO_MANDATE = "no_mandate"
    PAID = "paid"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class AdminTrialAttemptPath(StrEnum):
    GUEST_CHECKOUT = "guest_checkout"
    PARTNER = "partner"
    SWEEP = "sweep"
    TRIAL_START = "trial_start"

    def __str__(self) -> str:
        return str(self.value)

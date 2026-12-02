from enum import StrEnum


class AdminLifecycleSendOutcome(StrEnum):
    ADOPTED = "adopted"
    PURCHASED = "purchased"
    TRIAL_STARTED = "trial_started"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class ListAdminLifecycleSendsOutcome(StrEnum):
    ADOPTED = "adopted"
    NONE = "none"
    PURCHASED = "purchased"
    TRIAL_STARTED = "trial_started"

    def __str__(self) -> str:
        return str(self.value)

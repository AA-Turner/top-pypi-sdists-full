from enum import StrEnum


class TrialActivityState(StrEnum):
    ACTIVATED = "activated"
    NOT_STARTED = "not_started"
    SIGNED_IN = "signed_in"
    SITE_ADDED = "site_added"
    SITE_BUILT = "site_built"

    def __str__(self) -> str:
        return str(self.value)

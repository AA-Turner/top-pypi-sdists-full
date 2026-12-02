from enum import StrEnum


class DelegationVerdictOutcome(StrEnum):
    DELEGATED = "delegated"
    NOT_DELEGATED = "not_delegated"
    PROPAGATING = "propagating"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)

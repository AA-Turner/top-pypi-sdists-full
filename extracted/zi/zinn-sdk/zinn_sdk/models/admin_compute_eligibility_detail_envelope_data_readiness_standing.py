from enum import StrEnum


class AdminComputeEligibilityDetailEnvelopeDataReadinessStanding(StrEnum):
    CUSTOM = "custom"
    ESTABLISHED = "established"
    NEW = "new"

    def __str__(self) -> str:
        return str(self.value)

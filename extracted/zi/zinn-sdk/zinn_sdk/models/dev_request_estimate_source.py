from enum import StrEnum


class DevRequestEstimateSource(StrEnum):
    AI = "ai"
    AI_APPROVED = "ai_approved"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)

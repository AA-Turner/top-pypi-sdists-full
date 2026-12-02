from enum import StrEnum


class AdsAccountChecksRecommendationsDataItemOutcome(StrEnum):
    ACCEPTED = "accepted"
    IGNORED = "ignored"
    OWNER = "owner"
    PART = "part"

    def __str__(self) -> str:
        return str(self.value)

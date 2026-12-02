from enum import StrEnum


class AdsAskStatus(StrEnum):
    ANSWERED = "answered"
    FACTS_ONLY = "facts_only"
    FAILED = "failed"
    REFUSED = "refused"

    def __str__(self) -> str:
        return str(self.value)

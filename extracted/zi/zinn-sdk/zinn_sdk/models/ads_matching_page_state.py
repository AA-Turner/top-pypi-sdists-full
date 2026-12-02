from enum import StrEnum


class AdsMatchingPageState(StrEnum):
    CANDIDATE = "candidate"
    DISCARDED = "discarded"
    GENERATING = "generating"
    LIVE = "live"
    PUBLISHING = "publishing"
    READY = "ready"
    UNPUBLISHED = "unpublished"
    UNPUBLISHING = "unpublishing"

    def __str__(self) -> str:
        return str(self.value)

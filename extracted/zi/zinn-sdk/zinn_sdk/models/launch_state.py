from enum import StrEnum


class LaunchState(StrEnum):
    APPROVED = "approved"
    CHECKING = "checking"
    DRAFT = "draft"
    FAILED = "failed"
    LIVE = "live"
    NEEDS_PERSON = "needs_person"
    PARTLY_LIVE = "partly_live"
    REFUSED = "refused"
    SENDING = "sending"
    WITHDRAWN = "withdrawn"

    def __str__(self) -> str:
        return str(self.value)

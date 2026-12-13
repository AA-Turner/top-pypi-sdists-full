from enum import StrEnum


class PublisherApplicationCheckResult(StrEnum):
    NOT_FOUND = "not_found"
    UNANSWERED = "unanswered"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)

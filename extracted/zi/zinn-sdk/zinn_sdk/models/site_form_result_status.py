from enum import StrEnum


class SiteFormResultStatus(StrEnum):
    REFUSED = "refused"
    SENT = "sent"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class ReviewAdminGuestPostSiteBodyDecision(StrEnum):
    HELD = "held"
    RELEASED = "released"

    def __str__(self) -> str:
        return str(self.value)

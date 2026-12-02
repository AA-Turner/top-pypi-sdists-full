from enum import StrEnum


class GuestPostSiteHeldReview(StrEnum):
    HELD = "held"
    RELEASED = "released"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

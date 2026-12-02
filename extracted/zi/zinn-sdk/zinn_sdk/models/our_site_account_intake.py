from enum import StrEnum


class OurSiteAccountIntake(StrEnum):
    CLOSED = "closed"
    OPEN = "open"
    PRIVATE = "private"

    def __str__(self) -> str:
        return str(self.value)

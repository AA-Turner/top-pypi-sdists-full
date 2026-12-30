from enum import StrEnum


class TestingOfferLine(StrEnum):
    AFTER_LAUNCH = "after_launch"
    AFTER_PUBLISH = "after_publish"
    CARD = "card"

    def __str__(self) -> str:
        return str(self.value)

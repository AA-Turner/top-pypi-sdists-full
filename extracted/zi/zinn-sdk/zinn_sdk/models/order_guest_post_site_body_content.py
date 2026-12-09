from enum import StrEnum


class OrderGuestPostSiteBodyContent(StrEnum):
    AI = "ai"
    OWN = "own"
    SELLER = "seller"

    def __str__(self) -> str:
        return str(self.value)

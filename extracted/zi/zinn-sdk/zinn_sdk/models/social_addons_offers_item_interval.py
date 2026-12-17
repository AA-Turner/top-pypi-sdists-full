from enum import StrEnum


class SocialAddonsOffersItemInterval(StrEnum):
    MONTHLY = "monthly"

    def __str__(self) -> str:
        return str(self.value)

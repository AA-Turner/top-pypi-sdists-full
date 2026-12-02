from enum import StrEnum


class AdsCompetitorGroupVerdict(StrEnum):
    FREE_HOST = "free_host"
    WRONG_MARKET = "wrong_market"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class EmailMarketingSenderStatus(StrEnum):
    FAILING = "failing"
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    VERIFYING = "verifying"

    def __str__(self) -> str:
        return str(self.value)

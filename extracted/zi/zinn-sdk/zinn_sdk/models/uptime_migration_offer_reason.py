from enum import StrEnum


class UptimeMigrationOfferReason(StrEnum):
    DOWNTIME = "downtime"
    SLOW = "slow"

    def __str__(self) -> str:
        return str(self.value)

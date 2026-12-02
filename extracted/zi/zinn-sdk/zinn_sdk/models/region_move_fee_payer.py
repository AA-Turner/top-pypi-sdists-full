from enum import StrEnum


class RegionMoveFeePayer(StrEnum):
    ACCOUNT = "account"
    RESELLER = "reseller"

    def __str__(self) -> str:
        return str(self.value)

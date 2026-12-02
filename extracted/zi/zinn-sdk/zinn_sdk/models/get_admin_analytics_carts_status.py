from enum import StrEnum


class GetAdminAnalyticsCartsStatus(StrEnum):
    ABANDONED = "abandoned"
    CHECKING_OUT = "checking_out"
    CONVERTED = "converted"
    EXPIRED = "expired"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class AdsShieldClaimStatus(StrEnum):
    CREDITED = "credited"
    DECLINED = "declined"
    FILED = "filed"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class AdminComputeTrustWaiverScope(StrEnum):
    STAFF_ARRANGED = "staff_arranged"

    def __str__(self) -> str:
        return str(self.value)

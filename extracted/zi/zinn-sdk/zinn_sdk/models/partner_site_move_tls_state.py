from enum import StrEnum


class PartnerSiteMoveTlsState(StrEnum):
    DEFERRED = "deferred"
    FAILED = "failed"
    ISSUED = "issued"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)

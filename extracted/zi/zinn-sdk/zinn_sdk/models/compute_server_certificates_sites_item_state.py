from enum import StrEnum


class ComputeServerCertificatesSitesItemState(StrEnum):
    FAILED = "failed"
    ISSUED = "issued"
    NONE = "none"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)

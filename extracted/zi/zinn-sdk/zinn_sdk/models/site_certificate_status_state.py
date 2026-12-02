from enum import StrEnum


class SiteCertificateStatusState(StrEnum):
    FAILED = "failed"
    ISSUED = "issued"
    NONE = "none"
    PENDING = "pending"
    RETIRED = "retired"

    def __str__(self) -> str:
        return str(self.value)

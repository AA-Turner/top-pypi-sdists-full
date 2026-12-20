from enum import StrEnum


class ComputeServerCertificatesReason(StrEnum):
    NOT_MANAGED = "not_managed"

    def __str__(self) -> str:
        return str(self.value)

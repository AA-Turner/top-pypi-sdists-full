from enum import StrEnum


class SiteRecoveryAction(StrEnum):
    CONVERGE = "converge"
    REISSUECERTIFICATE = "reissueCertificate"

    def __str__(self) -> str:
        return str(self.value)

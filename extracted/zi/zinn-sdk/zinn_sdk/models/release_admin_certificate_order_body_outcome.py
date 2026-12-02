from enum import StrEnum


class ReleaseAdminCertificateOrderBodyOutcome(StrEnum):
    ATTACH = "attach"
    REOPEN = "reopen"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class SiteApplicationReinstallRunType0OutcomeType2Type1(StrEnum):
    FAILED = "failed"
    REINSTALLED = "reinstalled"

    def __str__(self) -> str:
        return str(self.value)

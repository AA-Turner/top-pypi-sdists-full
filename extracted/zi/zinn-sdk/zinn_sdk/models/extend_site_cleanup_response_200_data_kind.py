from enum import StrEnum


class ExtendSiteCleanupResponse200DataKind(StrEnum):
    NEVER_LAUNCHED = "never_launched"
    SUBSCRIPTION = "subscription"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)

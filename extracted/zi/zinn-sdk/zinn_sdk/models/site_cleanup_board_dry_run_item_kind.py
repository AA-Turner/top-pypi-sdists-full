from enum import StrEnum


class SiteCleanupBoardDryRunItemKind(StrEnum):
    NEVER_LAUNCHED = "never_launched"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class SiteCleanupBoardScheduledItemKind(StrEnum):
    NEVER_LAUNCHED = "never_launched"
    SUBSCRIPTION = "subscription"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)

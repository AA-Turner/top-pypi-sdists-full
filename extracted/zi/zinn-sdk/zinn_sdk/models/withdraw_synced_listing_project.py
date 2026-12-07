from enum import StrEnum


class WithdrawSyncedListingProject(StrEnum):
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

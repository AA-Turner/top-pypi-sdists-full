from enum import StrEnum


class AdsNoticeMatchItemsItemWhy(StrEnum):
    KEEPSMAXCPC = "keepsMaxCpc"
    NOMAXCPC = "noMaxCpc"
    NORSA = "noRsa"
    PAUSEDRSA = "pausedRsa"

    def __str__(self) -> str:
        return str(self.value)

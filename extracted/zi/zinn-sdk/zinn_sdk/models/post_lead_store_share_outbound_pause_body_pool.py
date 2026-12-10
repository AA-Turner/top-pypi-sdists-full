from enum import StrEnum


class PostLeadStoreShareOutboundPauseBodyPool(StrEnum):
    ZH_JOBS = "zh_jobs"
    ZH_LAUNCH = "zh_launch"
    ZH_MARKET = "zh_market"

    def __str__(self) -> str:
        return str(self.value)

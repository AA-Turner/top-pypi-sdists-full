from enum import StrEnum


class GetLeadStoreShareOutboundBoxesResponse200BoxesItemPool(StrEnum):
    LAUNCH_DIR = "launch_dir"
    ZH_CLAIMS = "zh_claims"
    ZH_GAMBLING = "zh_gambling"
    ZH_JOBS = "zh_jobs"
    ZH_LAUNCH = "zh_launch"
    ZH_MARKET = "zh_market"

    def __str__(self) -> str:
        return str(self.value)

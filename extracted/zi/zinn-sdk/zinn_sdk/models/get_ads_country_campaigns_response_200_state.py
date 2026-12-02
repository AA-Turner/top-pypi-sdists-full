from enum import StrEnum


class GetAdsCountryCampaignsResponse200State(StrEnum):
    HELD = "held"
    NONE = "none"
    OK = "ok"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)

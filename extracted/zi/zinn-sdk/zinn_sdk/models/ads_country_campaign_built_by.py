from enum import StrEnum


class AdsCountryCampaignBuiltBy(StrEnum):
    AUTOPILOT = "autopilot"
    YOU = "you"

    def __str__(self) -> str:
        return str(self.value)

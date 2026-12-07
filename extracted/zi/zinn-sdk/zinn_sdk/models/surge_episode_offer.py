from enum import StrEnum


class SurgeEpisodeOffer(StrEnum):
    BIGGER_PLAN = "bigger_plan"
    SURGE_BOOST = "surge_boost"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

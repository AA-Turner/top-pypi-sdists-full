from enum import StrEnum


class SeoEdgeAiBotsType0WhyNot(StrEnum):
    HELD = "held"
    NO_ZONE_CONTROL = "no_zone_control"
    SHARED_ZONE = "shared_zone"
    UNREADABLE = "unreadable"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

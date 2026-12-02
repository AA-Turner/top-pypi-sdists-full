from enum import StrEnum


class PartnerSiteMoveDnsSslModeType3Type1(StrEnum):
    FLEXIBLE = "flexible"
    FULL = "full"
    OFF = "off"
    STRICT = "strict"

    def __str__(self) -> str:
        return str(self.value)

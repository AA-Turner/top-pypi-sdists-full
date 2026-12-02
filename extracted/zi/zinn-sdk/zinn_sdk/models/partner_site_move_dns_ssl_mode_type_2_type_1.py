from enum import StrEnum


class PartnerSiteMoveDnsSslModeType2Type1(StrEnum):
    FLEXIBLE = "flexible"
    FULL = "full"
    OFF = "off"
    STRICT = "strict"

    def __str__(self) -> str:
        return str(self.value)

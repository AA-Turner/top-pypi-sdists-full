from enum import StrEnum


class PartnerSiteMoveDnsSslModeType1(StrEnum):
    FLEXIBLE = "flexible"
    FULL = "full"
    OFF = "off"
    STRICT = "strict"

    def __str__(self) -> str:
        return str(self.value)

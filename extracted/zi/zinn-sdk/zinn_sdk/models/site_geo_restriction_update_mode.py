from enum import StrEnum


class SiteGeoRestrictionUpdateMode(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"
    OFF = "off"

    def __str__(self) -> str:
        return str(self.value)

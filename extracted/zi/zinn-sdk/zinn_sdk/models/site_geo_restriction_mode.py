from enum import StrEnum


class SiteGeoRestrictionMode(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"
    OFF = "off"

    def __str__(self) -> str:
        return str(self.value)

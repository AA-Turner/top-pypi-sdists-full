from enum import StrEnum


class SiteGeoRestrictionApplyStatus(StrEnum):
    APPLIED = "applied"
    APPLYING = "applying"
    FAILED = "failed"
    STALE = "stale"

    def __str__(self) -> str:
        return str(self.value)

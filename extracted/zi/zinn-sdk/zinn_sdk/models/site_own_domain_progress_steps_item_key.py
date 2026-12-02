from enum import StrEnum


class SiteOwnDomainProgressStepsItemKey(StrEnum):
    FOUND = "found"
    LIVE = "live"
    SSL = "ssl"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)

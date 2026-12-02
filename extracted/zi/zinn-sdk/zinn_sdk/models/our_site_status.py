from enum import StrEnum


class OurSiteStatus(StrEnum):
    BUILDING = "building"
    LIVE = "live"
    NOT_STARTED = "not_started"

    def __str__(self) -> str:
        return str(self.value)

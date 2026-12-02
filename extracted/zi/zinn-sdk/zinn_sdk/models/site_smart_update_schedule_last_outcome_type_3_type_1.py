from enum import StrEnum


class SiteSmartUpdateScheduleLastOutcomeType3Type1(StrEnum):
    COULD_NOT_START = "could_not_start"
    CURRENT = "current"
    IN_FLIGHT = "in_flight"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    STAGING_EXISTS = "staging_exists"
    STARTED = "started"

    def __str__(self) -> str:
        return str(self.value)

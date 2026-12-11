from enum import StrEnum


class SiteRegionMoveOptionsBlockedReason(StrEnum):
    DNS_ELSEWHERE = "dns_elsewhere"
    MOVE_IN_PROGRESS = "move_in_progress"
    NOT_OFFERED = "not_offered"
    NOT_ON_FLEET = "not_on_fleet"
    NO_REGION_CHOICE = "no_region_choice"
    ON_OWN_SERVER = "on_own_server"

    def __str__(self) -> str:
        return str(self.value)

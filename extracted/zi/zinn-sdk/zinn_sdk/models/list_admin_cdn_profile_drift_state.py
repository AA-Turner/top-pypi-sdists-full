from enum import StrEnum


class ListAdminCdnProfileDriftState(StrEnum):
    DRIFTED = "drifted"
    UNCHECKED = "unchecked"
    UNKNOWN = "unknown"
    ZONE_ELSEWHERE = "zone_elsewhere"

    def __str__(self) -> str:
        return str(self.value)

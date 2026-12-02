from enum import StrEnum


class AdminCdnProfileDriftPageState(StrEnum):
    DRIFTED = "drifted"
    UNCHECKED = "unchecked"
    UNKNOWN = "unknown"
    ZONE_ELSEWHERE = "zone_elsewhere"

    def __str__(self) -> str:
        return str(self.value)

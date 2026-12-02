from enum import StrEnum


class AdminCdnProfileDriftRowOutcome(StrEnum):
    DRIFTED = "drifted"
    IN_STEP = "in_step"
    REAPPLIED = "reapplied"
    SKIPPED_UNDRIVABLE = "skipped_undrivable"
    UNKNOWN = "unknown"
    VALUE_0 = ""
    ZONE_ELSEWHERE = "zone_elsewhere"

    def __str__(self) -> str:
        return str(self.value)

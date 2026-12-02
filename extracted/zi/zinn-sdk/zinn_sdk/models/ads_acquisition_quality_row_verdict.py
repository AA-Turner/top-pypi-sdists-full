from enum import StrEnum


class AdsAcquisitionQualityRowVerdict(StrEnum):
    FINDING = "finding"
    HELD_BASELINE = "held_baseline"
    HELD_RATE = "held_rate"
    HELD_SAMPLE = "held_sample"
    OWNER_LOCKED = "owner_locked"

    def __str__(self) -> str:
        return str(self.value)

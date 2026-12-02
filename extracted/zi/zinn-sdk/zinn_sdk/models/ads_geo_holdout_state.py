from enum import StrEnum


class AdsGeoHoldoutState(StrEnum):
    DECLINED = "declined"
    DONE = "done"
    PROPOSED = "proposed"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)

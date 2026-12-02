from enum import StrEnum


class AiMoveHealthState(StrEnum):
    ON_TRACK = "on_track"
    SELF_HEALING = "self_healing"
    SLOW = "slow"
    WITH_TEAM = "with_team"

    def __str__(self) -> str:
        return str(self.value)

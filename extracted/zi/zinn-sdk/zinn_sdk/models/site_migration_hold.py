from enum import StrEnum


class SiteMigrationHold(StrEnum):
    MOVES_ENDED_POINTS_ELSEWHERE = "moves_ended_points_elsewhere"
    MOVE_IN_PROGRESS = "move_in_progress"
    NONE = "none"
    WAITS_FOR_YOUR_SWITCH = "waits_for_your_switch"

    def __str__(self) -> str:
        return str(self.value)

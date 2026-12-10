from enum import StrEnum


class UptimeIncidentStoryStepsItemCode(StrEnum):
    CONFIRMED = "confirmed"
    DOWN_DETECTED = "down_detected"
    ESCALATED = "escalated"
    ESCALATED_TEAM = "escalated_team"
    RECOVERED = "recovered"
    RESTARTED = "restarted"
    RESTORED_BACKUP = "restored_backup"
    STILL_DOWN = "still_down"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class UptimeIncidentStoryDataAffected(StrEnum):
    NOT_RECORDED = "not_recorded"

    def __str__(self) -> str:
        return str(self.value)

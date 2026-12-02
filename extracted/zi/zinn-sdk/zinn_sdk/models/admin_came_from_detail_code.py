from enum import StrEnum


class AdminCameFromDetailCode(StrEnum):
    NOT_RECORDED_YET = "not_recorded_yet"
    NO_VISIT = "no_visit"
    PARTNER = "partner"
    TOUCH = "touch"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class LicenceSeatPoolPosition(StrEnum):
    EXHAUSTED = "exhausted"
    OK = "ok"
    UNRECORDED = "unrecorded"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)

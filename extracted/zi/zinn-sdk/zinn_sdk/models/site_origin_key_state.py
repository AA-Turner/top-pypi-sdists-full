from enum import StrEnum


class SiteOriginKeyState(StrEnum):
    FAILED = "failed"
    IDLE = "idle"
    OVERLAP = "overlap"
    STAGED = "staged"

    def __str__(self) -> str:
        return str(self.value)

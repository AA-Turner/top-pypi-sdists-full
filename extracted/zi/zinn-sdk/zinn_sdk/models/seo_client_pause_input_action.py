from enum import StrEnum


class SeoClientPauseInputAction(StrEnum):
    PAUSE = "pause"
    RESUME = "resume"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class AdsVideoReadingType0State(StrEnum):
    ATTENTION = "attention"
    NOVIDEO = "noVideo"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)

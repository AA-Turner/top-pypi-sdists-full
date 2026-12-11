from enum import StrEnum


class SeoHowToShotCaption(StrEnum):
    FILL_PRESS = "fill_press"
    OPEN = "open"
    PRESS = "press"

    def __str__(self) -> str:
        return str(self.value)

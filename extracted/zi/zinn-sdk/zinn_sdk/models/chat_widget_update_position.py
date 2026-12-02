from enum import StrEnum


class ChatWidgetUpdatePosition(StrEnum):
    LEFT = "left"
    RIGHT = "right"

    def __str__(self) -> str:
        return str(self.value)

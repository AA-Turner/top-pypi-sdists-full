from enum import StrEnum


class AdminFloodActionTrigger(StrEnum):
    BOX_SATURATED = "box_saturated"
    DANGER = "danger"
    SUSTAINED = "sustained"

    def __str__(self) -> str:
        return str(self.value)

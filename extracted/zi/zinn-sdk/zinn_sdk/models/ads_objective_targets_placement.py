from enum import StrEnum


class AdsObjectiveTargetsPlacement(StrEnum):
    ABSOLUTE_TOP = "absolute_top"
    ANYWHERE = "anywhere"
    TOP = "top"
    VALUE_3 = ""

    def __str__(self) -> str:
        return str(self.value)

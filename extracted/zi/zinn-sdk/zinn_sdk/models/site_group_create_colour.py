from enum import StrEnum


class SiteGroupCreateColour(StrEnum):
    AMBER = "amber"
    BLUE = "blue"
    GREEN = "green"
    PINK = "pink"
    PURPLE = "purple"
    RED = "red"
    SLATE = "slate"
    TEAL = "teal"

    def __str__(self) -> str:
        return str(self.value)

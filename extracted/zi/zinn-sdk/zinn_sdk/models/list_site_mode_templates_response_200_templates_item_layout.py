from enum import StrEnum


class ListSiteModeTemplatesResponse200TemplatesItemLayout(StrEnum):
    BAND = "band"
    CARD = "card"
    CENTER = "center"
    START = "start"

    def __str__(self) -> str:
        return str(self.value)

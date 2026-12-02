from enum import StrEnum


class SitePluginUpdateHoldState(StrEnum):
    HOLDING = "holding"
    RELEASED = "released"

    def __str__(self) -> str:
        return str(self.value)

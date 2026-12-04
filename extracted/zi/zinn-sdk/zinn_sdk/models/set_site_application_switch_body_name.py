from enum import StrEnum


class SetSiteApplicationSwitchBodyName(StrEnum):
    DEBUG = "debug"
    MAINTENANCE = "maintenance"

    def __str__(self) -> str:
        return str(self.value)

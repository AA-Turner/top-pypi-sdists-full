from enum import StrEnum


class SiteOptinStateMode(StrEnum):
    DEFAULT = "default"
    OFF = "off"
    ON = "on"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class SiteOptinUpdateMode(StrEnum):
    DEFAULT = "default"
    OFF = "off"
    ON = "on"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class SiteScheduledTaskKind(StrEnum):
    COMMAND = "command"
    PHP = "php"
    URL = "url"
    WPCRON = "wpcron"

    def __str__(self) -> str:
        return str(self.value)

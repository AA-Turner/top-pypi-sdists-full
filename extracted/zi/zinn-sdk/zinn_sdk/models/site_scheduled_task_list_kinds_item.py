from enum import StrEnum


class SiteScheduledTaskListKindsItem(StrEnum):
    COMMAND = "command"
    PHP = "php"
    URL = "url"
    WPCRON = "wpcron"

    def __str__(self) -> str:
        return str(self.value)

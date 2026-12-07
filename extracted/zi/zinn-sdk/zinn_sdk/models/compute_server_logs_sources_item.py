from enum import StrEnum


class ComputeServerLogsSourcesItem(StrEnum):
    DATABASE = "database"
    SIGN_IN = "sign_in"
    SYSTEM = "system"
    WEB_ERROR = "web_error"

    def __str__(self) -> str:
        return str(self.value)

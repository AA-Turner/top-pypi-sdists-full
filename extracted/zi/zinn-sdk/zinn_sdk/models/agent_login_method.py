from enum import StrEnum


class AgentLoginMethod(StrEnum):
    APP_ACCOUNT = "app_account"
    OPEN = "open"
    PASSWORD = "password"
    TOKEN = "token"

    def __str__(self) -> str:
        return str(self.value)

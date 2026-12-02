from enum import StrEnum


class TransferAccessMethod(StrEnum):
    ADMIN_LOGIN = "admin_login"
    API_TOKEN = "api_token"
    APP_INSTALL = "app_install"
    FILES = "files"

    def __str__(self) -> str:
        return str(self.value)

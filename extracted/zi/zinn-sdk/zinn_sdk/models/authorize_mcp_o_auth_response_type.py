from enum import StrEnum


class AuthorizeMcpOAuthResponseType(StrEnum):
    CODE = "code"

    def __str__(self) -> str:
        return str(self.value)

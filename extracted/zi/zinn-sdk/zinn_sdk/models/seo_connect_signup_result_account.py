from enum import StrEnum


class SeoConnectSignupResultAccount(StrEnum):
    CREATED = "created"
    EXISTS = "exists"

    def __str__(self) -> str:
        return str(self.value)

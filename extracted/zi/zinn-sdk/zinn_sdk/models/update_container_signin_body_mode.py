from enum import StrEnum


class UpdateContainerSigninBodyMode(StrEnum):
    ANYONE = "anyone"
    LISTED = "listed"

    def __str__(self) -> str:
        return str(self.value)

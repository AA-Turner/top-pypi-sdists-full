from enum import StrEnum


class ContainerSigninReason(StrEnum):
    NOT_OPEN = "not_open"
    PREVIEW = "preview"
    SUSPENDED = "suspended"
    TRIAL = "trial"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

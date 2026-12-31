from enum import StrEnum


class ContainerBookingReason(StrEnum):
    NOT_OPEN = "not_open"
    PREVIEW = "preview"
    SIGNIN_OFF = "signin_off"
    SUSPENDED = "suspended"
    TRIAL = "trial"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

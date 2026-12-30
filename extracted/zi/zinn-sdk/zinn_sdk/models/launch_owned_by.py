from enum import StrEnum


class LaunchOwnedBy(StrEnum):
    CLIENT = "client"
    SELF = "self"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

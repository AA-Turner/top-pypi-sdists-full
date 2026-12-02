from enum import StrEnum


class SetSiteWordPressUpdatePolicyBodyCore(StrEnum):
    ALL = "all"
    MINOR = "minor"
    OFF = "off"

    def __str__(self) -> str:
        return str(self.value)

from enum import Enum


class EffectiveRoleHubType0(str, Enum):
    ALL = "all"

    def __str__(self) -> str:
        return str(self.value)

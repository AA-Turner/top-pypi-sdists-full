from enum import Enum


class RoleHubType0(str, Enum):
    ALL = "all"

    def __str__(self) -> str:
        return str(self.value)

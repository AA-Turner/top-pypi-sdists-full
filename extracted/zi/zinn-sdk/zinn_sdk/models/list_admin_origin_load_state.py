from enum import StrEnum


class ListAdminOriginLoadState(StrEnum):
    ALL = "all"
    SLOW = "slow"
    WATCHING = "watching"

    def __str__(self) -> str:
        return str(self.value)

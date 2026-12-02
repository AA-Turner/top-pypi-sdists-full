from enum import StrEnum


class OriginLoadStateState(StrEnum):
    QUIET = "quiet"
    SLOW = "slow"
    WATCHING = "watching"

    def __str__(self) -> str:
        return str(self.value)

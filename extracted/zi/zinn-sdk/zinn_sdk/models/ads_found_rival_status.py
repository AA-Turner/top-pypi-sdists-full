from enum import StrEnum


class AdsFoundRivalStatus(StrEnum):
    ADDED = "added"
    DISMISSED = "dismissed"
    NEW = "new"

    def __str__(self) -> str:
        return str(self.value)

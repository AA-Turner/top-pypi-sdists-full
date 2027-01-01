from enum import StrEnum


class Relationship(StrEnum):
    MEMBER = "member"
    OWNER = "owner"
    REQUESTER = "requester"
    WATCHER = "watcher"

    def __str__(self) -> str:
        return str(self.value)

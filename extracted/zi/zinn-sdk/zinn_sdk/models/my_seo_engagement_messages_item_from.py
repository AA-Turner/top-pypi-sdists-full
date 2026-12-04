from enum import StrEnum


class MySeoEngagementMessagesItemFrom(StrEnum):
    CLIENT = "client"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)

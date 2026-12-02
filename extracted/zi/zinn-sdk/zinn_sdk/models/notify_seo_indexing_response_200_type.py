from enum import StrEnum


class NotifySeoIndexingResponse200Type(StrEnum):
    URL_DELETED = "URL_DELETED"
    URL_UPDATED = "URL_UPDATED"

    def __str__(self) -> str:
        return str(self.value)

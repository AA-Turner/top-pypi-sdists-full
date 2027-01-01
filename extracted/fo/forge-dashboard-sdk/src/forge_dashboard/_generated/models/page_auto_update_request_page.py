from enum import StrEnum

class PageAutoUpdateRequestPage(StrEnum):
    BOTS = "bots"
    PULLREQUESTS = "pullRequests"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class PublicChatDeskLinksItemKey(StrEnum):
    KB = "kb"
    PRICING = "pricing"
    STATUS = "status"

    def __str__(self) -> str:
        return str(self.value)

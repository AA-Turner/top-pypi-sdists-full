from enum import StrEnum


class PostLeadStoreShareOutboundReplyResponse200Status(StrEnum):
    QUEUED = "queued"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class PostLeadStoreShareOutboundReplyProject(StrEnum):
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

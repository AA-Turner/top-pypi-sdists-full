from enum import StrEnum


class PostLeadStoreShareOutboundCancelProject(StrEnum):
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

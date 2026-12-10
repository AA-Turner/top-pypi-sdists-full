from enum import StrEnum


class PostLeadStoreShareOutboundPauseProject(StrEnum):
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

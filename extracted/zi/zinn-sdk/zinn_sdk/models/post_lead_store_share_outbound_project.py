from enum import StrEnum


class PostLeadStoreShareOutboundProject(StrEnum):
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

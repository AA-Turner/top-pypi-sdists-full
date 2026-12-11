from enum import StrEnum


class PostLeadStoreShareOutboundHoldProject(StrEnum):
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class GetLeadStoreShareOutboundStatusProject(StrEnum):
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

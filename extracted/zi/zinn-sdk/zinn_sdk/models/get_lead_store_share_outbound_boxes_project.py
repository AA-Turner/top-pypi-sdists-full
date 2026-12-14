from enum import StrEnum


class GetLeadStoreShareOutboundBoxesProject(StrEnum):
    LAUNCH = "launch"
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class GetLeadStoreShareOutboundRefusedProject(StrEnum):
    LAUNCH = "launch"
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

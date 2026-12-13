from enum import StrEnum


class PutLeadStoreShareOutboundRefusedProject(StrEnum):
    LAUNCH = "launch"
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

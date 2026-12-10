from enum import StrEnum


class GetLeadStoreShareOutboundRoomProject(StrEnum):
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)

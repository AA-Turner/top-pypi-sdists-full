from enum import StrEnum


class SeoEdgeUpdateResultAiBotsType0Mode(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"

    def __str__(self) -> str:
        return str(self.value)

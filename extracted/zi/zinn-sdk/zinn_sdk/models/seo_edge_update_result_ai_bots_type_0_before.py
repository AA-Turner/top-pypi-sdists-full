from enum import StrEnum


class SeoEdgeUpdateResultAiBotsType0Before(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"

    def __str__(self) -> str:
        return str(self.value)

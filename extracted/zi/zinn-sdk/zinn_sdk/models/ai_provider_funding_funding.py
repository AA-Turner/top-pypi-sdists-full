from enum import StrEnum


class AiProviderFundingFunding(StrEnum):
    BYO = "byo"
    CREDITS = "credits"
    INCLUDED = "included"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)

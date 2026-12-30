from enum import StrEnum


class DeployShowcaseRefusal(StrEnum):
    ADULT = "adult"
    BRAND = "brand"
    BROKEN = "broken"
    SCAM = "scam"
    UNFINISHED = "unfinished"
    VALUE_0 = ""
    WORDS = "words"

    def __str__(self) -> str:
        return str(self.value)

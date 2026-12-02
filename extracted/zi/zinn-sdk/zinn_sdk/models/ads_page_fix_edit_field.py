from enum import StrEnum


class AdsPageFixEditField(StrEnum):
    CTA = "cta"
    DESCRIPTION = "description"
    H1 = "h1"
    TITLE = "title"

    def __str__(self) -> str:
        return str(self.value)

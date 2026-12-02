from enum import StrEnum


class SeoContentRunKind(StrEnum):
    IMAGE = "image"
    ORIGINALITY = "originality"

    def __str__(self) -> str:
        return str(self.value)

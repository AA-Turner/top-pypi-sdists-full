from enum import StrEnum


class GeneratedImagePurpose(StrEnum):
    FEATURED = "featured"
    INLINE = "inline"
    STANDALONE = "standalone"

    def __str__(self) -> str:
        return str(self.value)

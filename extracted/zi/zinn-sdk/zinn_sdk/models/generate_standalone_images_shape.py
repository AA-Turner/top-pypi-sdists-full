from enum import StrEnum


class GenerateStandaloneImagesShape(StrEnum):
    SQUARE = "square"
    STANDARD = "standard"
    WIDE = "wide"

    def __str__(self) -> str:
        return str(self.value)

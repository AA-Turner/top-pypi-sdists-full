from enum import StrEnum


class AiRecipeWriteInlinePlacement(StrEnum):
    AFTER_INTRO = "after_intro"
    BETWEEN_SECTIONS = "between_sections"
    END = "end"

    def __str__(self) -> str:
        return str(self.value)

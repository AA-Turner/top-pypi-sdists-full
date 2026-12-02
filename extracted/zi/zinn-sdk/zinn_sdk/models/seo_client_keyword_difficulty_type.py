from enum import StrEnum


class SeoClientKeywordDifficultyType(StrEnum):
    EASY = "easy"
    HARD = "hard"
    MEDIUM = "medium"
    VALUE_3 = ""

    def __str__(self) -> str:
        return str(self.value)

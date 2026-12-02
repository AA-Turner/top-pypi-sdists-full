from enum import StrEnum


class KeywordCheckKeywordsItemTypeType1(StrEnum):
    EASY = "easy"
    HARD = "hard"
    MEDIUM = "medium"

    def __str__(self) -> str:
        return str(self.value)

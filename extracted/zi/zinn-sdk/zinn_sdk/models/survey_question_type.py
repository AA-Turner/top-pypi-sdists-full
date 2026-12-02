from enum import StrEnum


class SurveyQuestionType(StrEnum):
    LINK = "link"
    MULTIPLE_CHOICE = "multiple_choice"
    OPEN = "open"
    RATING = "rating"
    SINGLE_CHOICE = "single_choice"

    def __str__(self) -> str:
        return str(self.value)

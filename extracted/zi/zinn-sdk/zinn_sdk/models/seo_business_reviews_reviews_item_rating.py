from enum import StrEnum


class SeoBusinessReviewsReviewsItemRating(StrEnum):
    FIVE = "FIVE"
    FOUR = "FOUR"
    ONE = "ONE"
    STAR_RATING_UNSPECIFIED = "STAR_RATING_UNSPECIFIED"
    THREE = "THREE"
    TWO = "TWO"
    VALUE_6 = ""

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class SeoClientOrderInputSearchEnginesItem(StrEnum):
    GOOGLE = "google"
    NAVER = "naver"

    def __str__(self) -> str:
        return str(self.value)

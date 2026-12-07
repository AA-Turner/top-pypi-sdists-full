from enum import StrEnum


class SeoDeskClientDetailLatestRanksType0RowsItemEngine(StrEnum):
    BING = "bing"
    GOOGLE = "google"
    NAVER = "naver"

    def __str__(self) -> str:
        return str(self.value)

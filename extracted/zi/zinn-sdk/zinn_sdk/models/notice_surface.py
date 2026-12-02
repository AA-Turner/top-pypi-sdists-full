from enum import StrEnum


class NoticeSurface(StrEnum):
    BLOCKING = "blocking"
    CONTEXTUAL = "contextual"
    OVERVIEW = "overview"

    def __str__(self) -> str:
        return str(self.value)

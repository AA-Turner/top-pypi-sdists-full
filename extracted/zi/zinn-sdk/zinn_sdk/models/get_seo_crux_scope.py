from enum import StrEnum


class GetSeoCruxScope(StrEnum):
    ORIGIN = "origin"
    URL = "url"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class SeoCruxScope(StrEnum):
    ORIGIN = "origin"
    URL = "url"

    def __str__(self) -> str:
        return str(self.value)

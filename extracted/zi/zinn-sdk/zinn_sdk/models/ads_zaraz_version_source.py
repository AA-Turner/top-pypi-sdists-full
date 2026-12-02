from enum import StrEnum


class AdsZarazVersionSource(StrEnum):
    ADOPT = "adopt"
    INSTALL = "install"
    SEEN = "seen"
    UNDO = "undo"

    def __str__(self) -> str:
        return str(self.value)

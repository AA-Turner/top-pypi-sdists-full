from enum import StrEnum


class AdsWordPressSiteZarazHealthShortPathType2Type1(StrEnum):
    BOTH = "both"
    BROWSER = "browser"
    SERVER = "server"

    def __str__(self) -> str:
        return str(self.value)

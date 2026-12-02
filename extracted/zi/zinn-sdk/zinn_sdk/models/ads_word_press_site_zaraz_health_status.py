from enum import StrEnum


class AdsWordPressSiteZarazHealthStatus(StrEnum):
    CANNOTATTRIBUTE = "cannotAttribute"
    GAP = "gap"
    NOCHECK = "noCheck"
    NOTZARAZ = "notZaraz"
    OK = "ok"
    PATHSHORT = "pathShort"
    TOOFEW = "tooFew"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)

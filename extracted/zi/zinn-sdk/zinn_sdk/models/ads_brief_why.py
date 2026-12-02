from enum import StrEnum


class AdsBriefWhy(StrEnum):
    BESTRETURN = "bestReturn"
    HELD = "held"
    NORETURN = "noReturn"
    OFFTARGET = "offTarget"
    OTHERCURRENCY = "otherCurrency"
    TESTSHARE = "testShare"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)

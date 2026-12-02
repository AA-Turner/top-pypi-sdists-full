from enum import StrEnum


class SiteMailSenderLastHeldMode(StrEnum):
    HOLD = "hold"
    MEASURE = "measure"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

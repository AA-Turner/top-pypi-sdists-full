from enum import StrEnum


class EmailMarketingSenderCreateTls(StrEnum):
    IMPLICIT = "implicit"
    STARTTLS = "starttls"

    def __str__(self) -> str:
        return str(self.value)

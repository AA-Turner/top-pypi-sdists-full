from enum import StrEnum


class SiteOwnVpsWebServersItemCode(StrEnum):
    LITESPEED = "litespeed"
    OPENLITESPEED = "openlitespeed"

    def __str__(self) -> str:
        return str(self.value)

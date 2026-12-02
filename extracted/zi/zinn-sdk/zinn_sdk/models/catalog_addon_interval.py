from enum import StrEnum


class CatalogAddonInterval(StrEnum):
    MONTHLY = "monthly"
    ONE_OFF = "one_off"

    def __str__(self) -> str:
        return str(self.value)

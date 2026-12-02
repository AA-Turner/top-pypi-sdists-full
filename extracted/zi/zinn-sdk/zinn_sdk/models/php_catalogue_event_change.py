from enum import StrEnum


class PhpCatalogueEventChange(StrEnum):
    AWAITING_INSTALL = "awaiting_install"
    DEMOTED = "demoted"
    OFFERED = "offered"
    PROMOTED_DEFAULT = "promoted_default"

    def __str__(self) -> str:
        return str(self.value)

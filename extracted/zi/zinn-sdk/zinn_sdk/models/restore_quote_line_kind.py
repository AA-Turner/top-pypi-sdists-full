from enum import StrEnum


class RestoreQuoteLineKind(StrEnum):
    DOMAIN_RESTORE = "domain_restore"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class StorePeopleSyncedRejectedItemCode(StrEnum):
    CONTACTLIMIT = "contactLimit"
    EMAILINVALID = "emailInvalid"
    EXTERNALIDINVALID = "externalIdInvalid"
    ITEMINVALID = "itemInvalid"
    OPINVALID = "opInvalid"
    SOURCEINVALID = "sourceInvalid"

    def __str__(self) -> str:
        return str(self.value)

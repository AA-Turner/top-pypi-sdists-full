from enum import StrEnum


class PostLeadStoreShareLookupResponse200ResultsItemError(StrEnum):
    BAD_ITEM = "bad_item"

    def __str__(self) -> str:
        return str(self.value)

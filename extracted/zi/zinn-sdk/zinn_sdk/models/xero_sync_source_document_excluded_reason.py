from enum import StrEnum


class XeroSyncSourceDocumentExcludedReason(StrEnum):
    INTERNAL_ORG = "internal_org"
    STAFF_ORG = "staff_org"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

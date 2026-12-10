from enum import StrEnum


class OrgDomainClaimRecordPurpose(StrEnum):
    OWNERSHIP = "ownership"

    def __str__(self) -> str:
        return str(self.value)

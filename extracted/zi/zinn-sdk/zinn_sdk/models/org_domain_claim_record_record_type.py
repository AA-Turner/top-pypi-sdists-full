from enum import StrEnum


class OrgDomainClaimRecordRecordType(StrEnum):
    TXT = "TXT"

    def __str__(self) -> str:
        return str(self.value)

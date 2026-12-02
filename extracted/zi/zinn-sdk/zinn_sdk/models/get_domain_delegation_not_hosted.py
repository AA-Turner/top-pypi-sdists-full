from enum import StrEnum


class GetDomainDelegationNotHosted(StrEnum):
    NO_CONTENT = "no_content"

    def __str__(self) -> str:
        return str(self.value)

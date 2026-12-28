from enum import StrEnum


class StartContainerDomainOneStepResponse200RecordType(StrEnum):
    CNAME = "CNAME"

    def __str__(self) -> str:
        return str(self.value)

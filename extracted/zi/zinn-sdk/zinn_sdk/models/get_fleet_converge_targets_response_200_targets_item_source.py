from enum import StrEnum


class GetFleetConvergeTargetsResponse200TargetsItemSource(StrEnum):
    PROVIDER = "provider"
    RECORDED = "recorded"

    def __str__(self) -> str:
        return str(self.value)

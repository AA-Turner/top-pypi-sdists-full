from enum import StrEnum


class GetFleetConvergeTargetsResponse200TargetsItemStack(StrEnum):
    STANDARD = "standard"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

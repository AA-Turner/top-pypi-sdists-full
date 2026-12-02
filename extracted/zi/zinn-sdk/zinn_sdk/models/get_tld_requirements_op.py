from enum import StrEnum


class GetTldRequirementsOp(StrEnum):
    REGISTER = "register"
    TRANSFER = "transfer"

    def __str__(self) -> str:
        return str(self.value)

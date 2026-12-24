from enum import StrEnum


class GetDeployButtonResponse400Code(StrEnum):
    INVALID_REPO = "invalid_repo"

    def __str__(self) -> str:
        return str(self.value)

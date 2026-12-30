from enum import StrEnum


class ContainerShowcaseState(StrEnum):
    APPROVED = "approved"
    PENDING = "pending"
    REFUSED = "refused"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

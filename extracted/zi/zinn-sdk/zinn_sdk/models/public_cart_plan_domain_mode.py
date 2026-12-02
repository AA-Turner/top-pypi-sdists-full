from enum import StrEnum


class PublicCartPlanDomainMode(StrEnum):
    EXTERNAL = "external"
    REGISTER = "register"

    def __str__(self) -> str:
        return str(self.value)

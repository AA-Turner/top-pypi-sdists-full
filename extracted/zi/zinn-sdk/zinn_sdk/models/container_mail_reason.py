from enum import StrEnum


class ContainerMailReason(StrEnum):
    FREE_PLAN = "free_plan"
    NO_DOMAIN = "no_domain"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)

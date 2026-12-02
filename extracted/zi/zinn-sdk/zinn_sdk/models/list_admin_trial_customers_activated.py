from enum import StrEnum


class ListAdminTrialCustomersActivated(StrEnum):
    NO = "no"
    YES = "yes"

    def __str__(self) -> str:
        return str(self.value)

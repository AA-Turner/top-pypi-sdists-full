from enum import StrEnum


class ListAdminCustomersOrdering(StrEnum):
    CREATED = "created"
    NAME = "name"
    VALUE_1 = "-created"
    VALUE_3 = "-name"

    def __str__(self) -> str:
        return str(self.value)

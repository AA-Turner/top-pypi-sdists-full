from enum import StrEnum


class ListManagedHostsOrdering(StrEnum):
    CREATED = "created"
    ESTATE = "estate"
    NAME = "name"
    VALUE_1 = "-name"
    VALUE_3 = "-estate"
    VALUE_5 = "-created"

    def __str__(self) -> str:
        return str(self.value)

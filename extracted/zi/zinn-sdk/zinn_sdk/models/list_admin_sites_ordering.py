from enum import StrEnum


class ListAdminSitesOrdering(StrEnum):
    CREATED = "created"
    DOMAIN = "domain"
    STATUS = "status"
    VALUE_1 = "-created"
    VALUE_3 = "-domain"
    VALUE_5 = "-status"

    def __str__(self) -> str:
        return str(self.value)

from enum import StrEnum


class LeadsSearchRequestSort(StrEnum):
    COMPANY = "company"
    COUNTRY = "country"
    GRADE = "grade"
    NEWEST = "newest"

    def __str__(self) -> str:
        return str(self.value)

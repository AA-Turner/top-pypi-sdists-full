from enum import StrEnum


class AgedDomainOrderStaffChecksItemStage(StrEnum):
    PAID = "paid"
    PLACED = "placed"

    def __str__(self) -> str:
        return str(self.value)
